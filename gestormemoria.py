# -*- coding: utf-8 -*-
"""
gestormemoria.py  -  Práctica 3 de Sistemas Operativos (2026/2027)
Simulación de gestión de memoria con PARTICIONES DINÁMICAS.

Algoritmos de asignación de particiones:
    1) Peor hueco  -> se elige el hueco MÁS GRANDE donde quepa el proceso
    2) Mejor hueco -> se elige el hueco MÁS PEQUEÑO donde quepa el proceso

Entrada : fichero con una línea por proceso
          <Proceso> <Instante_llegada> <Memoria_requerida> <Tiempo_de_ejecución>
Salida  : fichero "particiones.txt" con el estado de la memoria en cada
          instante en que entra o sale algún proceso, y un gráfico en ventana.

Uso:
    python gestormemoria.py [fichero_entrada]            -> abre la ventana gráfica
    python gestormemoria.py [fichero_entrada] --consola  -> menú en modo texto
"""

import sys
import os

MEMORIA_TOTAL = 2000      # memoria total del sistema
UNIDAD_MINIMA = 100       # unidad mínima de asignación
FICHERO_SALIDA = "particiones.txt"


# ---------------------------------------------------------------------------
#  ESTRUCTURAS DE DATOS
# ---------------------------------------------------------------------------

class Proceso:
    """Un proceso leído del fichero de entrada."""

    def __init__(self, nombre, llegada, memoria, duracion):
        self.nombre = nombre
        self.llegada = llegada          # instante en el que llega
        self.memoria = memoria          # memoria que pide (tal cual viene)
        self.duracion = duracion        # tiempo de ejecución
        # La memoria se asigna en bloques de 100: 195 -> 200, 235 -> 300 ...
        self.tamano = redondear(memoria)
        self.inicio = None              # instante en el que entra en memoria
        self.fin = None                 # instante en el que sale de memoria


class Particion:
    """Un trozo de memoria: o está ocupado por un proceso o es un hueco."""

    def __init__(self, direccion, tamano, proceso=None):
        self.direccion = direccion      # dirección de inicio
        self.tamano = tamano            # tamaño
        self.proceso = proceso          # None si es un hueco

    def es_hueco(self):
        return self.proceso is None

    def texto(self):
        estado = "hueco" if self.es_hueco() else self.proceso.nombre
        return "[%d %s %d]" % (self.direccion, estado, self.tamano)


def redondear(memoria):
    """Redondea hacia arriba al siguiente múltiplo de la unidad mínima (100)."""
    bloques = (memoria + UNIDAD_MINIMA - 1) // UNIDAD_MINIMA
    return bloques * UNIDAD_MINIMA


# ---------------------------------------------------------------------------
#  LOS DOS ALGORITMOS DE ASIGNACIÓN
#  Reciben la lista de particiones y el tamaño que se necesita.
#  Devuelven la posición (índice) del hueco elegido, o None si no cabe.
# ---------------------------------------------------------------------------

def peor_hueco(memoria, tamano):
    """PEOR HUECO: de todos los huecos donde cabe, el MÁS GRANDE."""
    elegido = None
    for i, particion in enumerate(memoria):
        if particion.es_hueco() and particion.tamano >= tamano:
            if elegido is None or particion.tamano > memoria[elegido].tamano:
                elegido = i
    return elegido


def mejor_hueco(memoria, tamano):
    """MEJOR HUECO: de todos los huecos donde cabe, el MÁS PEQUEÑO."""
    elegido = None
    for i, particion in enumerate(memoria):
        if particion.es_hueco() and particion.tamano >= tamano:
            if elegido is None or particion.tamano < memoria[elegido].tamano:
                elegido = i
    return elegido

# Nota: si hay dos huecos iguales, se queda el primero (el de dirección más
# baja), porque solo se cambia de hueco cuando el nuevo es estrictamente
# mayor (peor hueco) o estrictamente menor (mejor hueco).


ALGORITMOS = {
    "1": ("Peor hueco", peor_hueco),
    "2": ("Mejor hueco", mejor_hueco),
}


# ---------------------------------------------------------------------------
#  OPERACIONES SOBRE LA MEMORIA
# ---------------------------------------------------------------------------

def asignar(memoria, indice, proceso):
    """Mete el proceso al principio del hueco 'indice'.
    Si sobra espacio, lo que sobra sigue siendo un hueco más pequeño."""
    hueco = memoria[indice]
    nueva = Particion(hueco.direccion, proceso.tamano, proceso)
    sobra = hueco.tamano - proceso.tamano
    if sobra > 0:
        resto = Particion(hueco.direccion + proceso.tamano, sobra)
        memoria[indice:indice + 1] = [nueva, resto]
    else:
        memoria[indice] = nueva


def liberar(memoria, proceso):
    """Saca el proceso de memoria: su partición pasa a ser un hueco y
    se junta con los huecos que tenga al lado (compactación de huecos
    contiguos)."""
    for particion in memoria:
        if particion.proceso is proceso:
            particion.proceso = None
    juntar_huecos(memoria)


def juntar_huecos(memoria):
    """Si hay dos huecos seguidos, los une en uno solo."""
    i = 0
    while i < len(memoria) - 1:
        if memoria[i].es_hueco() and memoria[i + 1].es_hueco():
            memoria[i].tamano += memoria[i + 1].tamano
            del memoria[i + 1]
        else:
            i += 1


def estado_texto(memoria):
    return " ".join(p.texto() for p in memoria)


def copiar_estado(memoria):
    """Foto de la memoria en este instante (para el fichero y el gráfico)."""
    return [(p.direccion, "hueco" if p.es_hueco() else p.proceso.nombre,
             p.tamano) for p in memoria]


# ---------------------------------------------------------------------------
#  LECTURA DEL FICHERO
# ---------------------------------------------------------------------------

def leer_procesos(ruta):
    procesos = []
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        for numero, linea in enumerate(f, start=1):
            partes = linea.split()
            if not partes:
                continue                      # línea vacía: se ignora
            if len(partes) != 4:
                print("Aviso: línea %d mal escrita, se ignora: %s"
                      % (numero, linea.strip()))
                continue
            nombre = partes[0]
            llegada, memoria, duracion = int(partes[1]), int(partes[2]), int(partes[3])
            procesos.append(Proceso(nombre, llegada, memoria, duracion))
    # Se ordenan por instante de llegada (si empatan, se respeta el orden
    # del fichero)
    procesos.sort(key=lambda p: p.llegada)
    return procesos


# ---------------------------------------------------------------------------
#  SIMULACIÓN
# ---------------------------------------------------------------------------

def simular(procesos, algoritmo):
    """Ejecuta la simulación con el algoritmo elegido.
    Devuelve una lista de (instante, foto_de_la_memoria), una por cada
    instante en el que entra o sale algún proceso."""
    memoria = [Particion(0, MEMORIA_TOTAL)]   # al principio: un único hueco
    pendientes = list(procesos)               # aún no han llegado
    cola = []                                 # han llegado pero no caben
    en_memoria = []                           # están ejecutándose
    historial = []

    for p in procesos:
        p.inicio = None
        p.fin = None

    while pendientes or cola or en_memoria:
        # 1) ¿Cuál es el siguiente instante en el que pasa algo?
        #    (llega un proceso o termina uno)
        candidatos = []
        if pendientes:
            candidatos.append(pendientes[0].llegada)
        if en_memoria:
            candidatos.append(min(p.fin for p in en_memoria))
        if not candidatos:
            break       # quedan procesos en cola que no caben nunca
        t = min(candidatos)
        hay_cambio = False

        # 2) Primero salen los procesos que terminan en este instante
        for p in [p for p in en_memoria if p.fin == t]:
            liberar(memoria, p)
            en_memoria.remove(p)
            hay_cambio = True

        # 3) Los que llegan en este instante se ponen en la cola
        while pendientes and pendientes[0].llegada == t:
            p = pendientes.pop(0)
            if p.tamano > MEMORIA_TOTAL:
                print("Aviso: %s pide %d y no cabe nunca en memoria, se descarta"
                      % (p.nombre, p.memoria))
                continue
            cola.append(p)

        # 4) Se intenta meter en memoria a los de la cola, por orden de llegada
        for p in list(cola):
            indice = algoritmo(memoria, p.tamano)
            if indice is not None:
                asignar(memoria, indice, p)
                p.inicio = t
                p.fin = t + p.duracion
                cola.remove(p)
                en_memoria.append(p)
                hay_cambio = True

        # 5) Si ha entrado o salido alguien, se guarda el estado
        if hay_cambio:
            historial.append((t, copiar_estado(memoria)))

    return historial


def guardar_fichero(historial, ruta=FICHERO_SALIDA):
    with open(ruta, "w", encoding="utf-8") as f:
        for t, estado in historial:
            partes = " ".join("[%d %s %d]" % e for e in estado)
            f.write("%d %s\n" % (t, partes))


def texto_historial(historial):
    return "\n".join("%d %s" % (t, " ".join("[%d %s %d]" % e for e in estado))
                     for t, estado in historial)


# ---------------------------------------------------------------------------
#  MODO CONSOLA (menú en texto)
# ---------------------------------------------------------------------------

def menu_consola(ruta):
    while True:
        print()
        print("===== GESTOR DE MEMORIA (particiones dinámicas) =====")
        print("Fichero de entrada:", ruta)
        print("1. Peor hueco")
        print("2. Mejor hueco")
        print("3. Salir")
        opcion = input("Elige una opción: ").strip()
        if opcion == "3":
            break
        if opcion not in ALGORITMOS:
            print("Opción no válida")
            continue
        nombre, algoritmo = ALGORITMOS[opcion]
        procesos = leer_procesos(ruta)
        historial = simular(procesos, algoritmo)
        guardar_fichero(historial)
        print("\n--- %s ---" % nombre)
        print(texto_historial(historial))
        print("\nResultado guardado en", FICHERO_SALIDA)


# ---------------------------------------------------------------------------
#  MODO GRÁFICO (ventana con tkinter)
# ---------------------------------------------------------------------------

COLORES = ["#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#76B7B2",
           "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#86BCB6"]


def lanzar_ventana(ruta_inicial):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    ventana = tk.Tk()
    ventana.title("Gestor de memoria - particiones dinámicas")
    ventana.geometry("1100x720")

    ruta = tk.StringVar(value=ruta_inicial or "")
    opcion = tk.StringVar(value="1")
    datos = {"historial": [], "paso": 0, "colores": {}}

    # ---- Barra superior: fichero + menú de algoritmos ----
    arriba = ttk.Frame(ventana, padding=8)
    arriba.pack(fill="x")
    ttk.Label(arriba, text="Fichero:").pack(side="left")
    ttk.Entry(arriba, textvariable=ruta, width=40).pack(side="left", padx=4)

    def elegir_fichero():
        r = filedialog.askopenfilename(title="Elige el fichero de procesos")
        if r:
            ruta.set(r)
    ttk.Button(arriba, text="Abrir...", command=elegir_fichero).pack(side="left")

    ttk.Label(arriba, text="   Algoritmo:").pack(side="left")
    ttk.Radiobutton(arriba, text="Peor hueco", variable=opcion,
                    value="1").pack(side="left")
    ttk.Radiobutton(arriba, text="Mejor hueco", variable=opcion,
                    value="2").pack(side="left")

    aviso = ttk.Label(ventana, text="", foreground="#555", padding=(8, 0))

    # ---- Pestañas ----
    pestanas = ttk.Notebook(ventana)

    # Pestaña 1: todos los instantes, uno debajo de otro
    marco_todo = ttk.Frame(pestanas)
    lienzo = tk.Canvas(marco_todo, background="white")
    barra = ttk.Scrollbar(marco_todo, orient="vertical", command=lienzo.yview)
    lienzo.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    lienzo.pack(side="left", fill="both", expand=True)
    pestanas.add(marco_todo, text="Evolución de la memoria")

    # Pestaña 2: paso a paso
    marco_paso = ttk.Frame(pestanas)
    lienzo_paso = tk.Canvas(marco_paso, background="white", height=330)
    lienzo_paso.pack(fill="both", expand=True)
    botones = ttk.Frame(marco_paso, padding=6)
    botones.pack()
    pestanas.add(marco_paso, text="Paso a paso")

    # Pestaña 3: el texto de particiones.txt
    marco_txt = ttk.Frame(pestanas)
    caja = tk.Text(marco_txt, font=("Courier", 10), wrap="none")
    caja.pack(fill="both", expand=True)
    pestanas.add(marco_txt, text="particiones.txt")

    # Pestaña 4: tabla de procesos
    marco_tabla = ttk.Frame(pestanas)
    columnas = ("proceso", "llegada", "pide", "asignado", "duracion",
                "entra", "sale", "espera")
    tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings")
    titulos = ["Proceso", "Llegada", "Memoria pedida", "Memoria asignada",
               "Duración", "Entra en memoria", "Sale", "Tiempo de espera"]
    for c, tit in zip(columnas, titulos):
        tabla.heading(c, text=tit)
        tabla.column(c, width=120, anchor="center")
    tabla.pack(fill="both", expand=True)
    pestanas.add(marco_tabla, text="Procesos")

    def color_de(nombre):
        if nombre == "hueco":
            return "#EEEEEE"
        if nombre not in datos["colores"]:
            datos["colores"][nombre] = COLORES[len(datos["colores"]) % len(COLORES)]
        return datos["colores"][nombre]

    def dibujar_barra(c, x0, y, ancho, alto, estado, letra=8):
        """Dibuja una barra de memoria: cada partición es un rectángulo
        proporcional a su tamaño."""
        escala = ancho / MEMORIA_TOTAL
        for direccion, nombre, tamano in estado:
            xa = x0 + direccion * escala
            xb = x0 + (direccion + tamano) * escala
            c.create_rectangle(xa, y, xb, y + alto, fill=color_de(nombre),
                               outline="#333")
            texto_color = "#777" if nombre == "hueco" else "white"
            c.create_text((xa + xb) / 2, y + alto / 2 - letra * 0.7,
                          text=nombre, fill=texto_color,
                          font=("Arial", letra, "bold"))
            c.create_text((xa + xb) / 2, y + alto / 2 + letra * 0.8,
                          text=str(tamano), fill=texto_color,
                          font=("Arial", letra - 1))
            c.create_text(xa, y + alto + 2, text=str(direccion), anchor="n",
                          font=("Arial", letra - 2), fill="#444")
        c.create_text(x0 + ancho, y + alto + 2, text=str(MEMORIA_TOTAL),
                      anchor="n", font=("Arial", letra - 2), fill="#444")

    def dibujar_todo():
        lienzo.delete("all")
        x0, ancho, alto, sep = 90, 900, 34, 58
        nombre_alg = ALGORITMOS[opcion.get()][0]
        lienzo.create_text(x0, 18, anchor="w", font=("Arial", 12, "bold"),
                           text="Algoritmo: %s   (memoria total %d, unidad %d)"
                           % (nombre_alg, MEMORIA_TOTAL, UNIDAD_MINIMA))
        y = 45
        for t, estado in datos["historial"]:
            lienzo.create_text(x0 - 12, y + alto / 2, anchor="e",
                               text="t = %d" % t, font=("Arial", 10, "bold"))
            dibujar_barra(lienzo, x0, y, ancho, alto, estado)
            y += sep
        lienzo.configure(scrollregion=(0, 0, x0 + ancho + 40, y + 20))

    def dibujar_paso():
        lienzo_paso.delete("all")
        hist = datos["historial"]
        if not hist:
            return
        i = datos["paso"]
        t, estado = hist[i]
        x0, ancho = 50, 980
        lienzo_paso.create_text(x0, 30, anchor="w", font=("Arial", 16, "bold"),
                                text="Instante %d   (paso %d de %d)"
                                % (t, i + 1, len(hist)))
        dibujar_barra(lienzo_paso, x0, 70, ancho, 110, estado, letra=12)
        # Qué ha cambiado respecto al paso anterior
        antes = set(n for _, n, _ in hist[i - 1][1]) if i > 0 else set()
        ahora = set(n for _, n, _ in estado)
        entran = sorted(ahora - antes - {"hueco"})
        salen = sorted(antes - ahora - {"hueco"})
        y = 230
        if entran:
            lienzo_paso.create_text(x0, y, anchor="w", fill="#2E7D32",
                                    font=("Arial", 12),
                                    text="Entran: " + ", ".join(entran))
            y += 26
        if salen:
            lienzo_paso.create_text(x0, y, anchor="w", fill="#C62828",
                                    font=("Arial", 12),
                                    text="Salen: " + ", ".join(salen))
            y += 26
        libre = sum(tam for _, n, tam in estado if n == "hueco")
        huecos = sum(1 for _, n, _ in estado if n == "hueco")
        lienzo_paso.create_text(x0, y, anchor="w", font=("Arial", 12),
                                text="Memoria libre: %d en %d hueco(s)"
                                % (libre, huecos))

    def mover(delta):
        if datos["historial"]:
            datos["paso"] = max(0, min(len(datos["historial"]) - 1,
                                       datos["paso"] + delta))
            dibujar_paso()

    ttk.Button(botones, text="<< Anterior", command=lambda: mover(-1)).pack(side="left", padx=5)
    ttk.Button(botones, text="Siguiente >>", command=lambda: mover(1)).pack(side="left", padx=5)

    def simular_ventana():
        if not ruta.get() or not os.path.isfile(ruta.get()):
            messagebox.showerror("Error", "Elige un fichero de entrada que exista")
            return
        nombre, algoritmo = ALGORITMOS[opcion.get()]
        procesos = leer_procesos(ruta.get())
        historial = simular(procesos, algoritmo)
        guardar_fichero(historial)
        datos["historial"] = historial
        datos["paso"] = 0
        datos["colores"] = {}
        dibujar_todo()
        dibujar_paso()
        caja.delete("1.0", "end")
        caja.insert("1.0", texto_historial(historial))
        for fila in tabla.get_children():
            tabla.delete(fila)
        for p in procesos:
            espera = (p.inicio - p.llegada) if p.inicio is not None else "-"
            tabla.insert("", "end", values=(p.nombre, p.llegada, p.memoria,
                                            p.tamano, p.duracion,
                                            p.inicio, p.fin, espera))
        aviso.configure(text="%s: %d instantes con cambios. Resultado guardado en %s"
                        % (nombre, len(historial),
                           os.path.abspath(FICHERO_SALIDA)))

    ttk.Button(arriba, text="Simular", command=simular_ventana).pack(side="left", padx=10)
    aviso.pack(fill="x")
    pestanas.pack(fill="both", expand=True, padx=8, pady=8)

    ventana.bind("<Left>", lambda e: mover(-1))
    ventana.bind("<Right>", lambda e: mover(1))
    if ruta.get():
        simular_ventana()
    ventana.mainloop()


# ---------------------------------------------------------------------------
#  PROGRAMA PRINCIPAL
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    entrada = argumentos[0] if argumentos else ""
    if "--consola" in sys.argv:
        if not entrada:
            entrada = input("Nombre del fichero de entrada: ").strip()
        menu_consola(entrada)
    else:
        lanzar_ventana(entrada)
