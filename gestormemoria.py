import sys
import os

MEMORIA_TOTAL = 2000
UNIDAD_MINIMA = 100
FICHERO_SALIDA = "particiones.txt"


class Proceso:

    def __init__(self, nombre, llegada, memoria, duracion):
        self.nombre = nombre
        self.llegada = llegada
        self.memoria = memoria
        self.duracion = duracion
        self.tamano = redondear(memoria)
        self.inicio = None
        self.fin = None


class Particion:

    def __init__(self, direccion, tamano, proceso=None):
        self.direccion = direccion
        self.tamano = tamano
        self.proceso = proceso

    def es_hueco(self):
        return self.proceso is None

    def texto(self):
        estado = "hueco" if self.es_hueco() else self.proceso.nombre
        return "[%d %s %d]" % (self.direccion, estado, self.tamano)


def redondear(memoria):
    bloques = (memoria + UNIDAD_MINIMA - 1) // UNIDAD_MINIMA
    return bloques * UNIDAD_MINIMA


def peor_hueco(memoria, tamano):
    elegido = None
    for i, particion in enumerate(memoria):
        if particion.es_hueco() and particion.tamano >= tamano:
            if elegido is None or particion.tamano > memoria[elegido].tamano:
                elegido = i
    return elegido


def mejor_hueco(memoria, tamano):
    elegido = None
    for i, particion in enumerate(memoria):
        if particion.es_hueco() and particion.tamano >= tamano:
            if elegido is None or particion.tamano < memoria[elegido].tamano:
                elegido = i
    return elegido


ALGORITMOS = {
    "1": ("Peor hueco", peor_hueco),
    "2": ("Mejor hueco", mejor_hueco),
}


def asignar(memoria, indice, proceso):
    hueco = memoria[indice]
    nueva = Particion(hueco.direccion, proceso.tamano, proceso)
    sobra = hueco.tamano - proceso.tamano
    if sobra > 0:
        resto = Particion(hueco.direccion + proceso.tamano, sobra)
        memoria[indice:indice + 1] = [nueva, resto]
    else:
        memoria[indice] = nueva


def liberar(memoria, proceso):
    for particion in memoria:
        if particion.proceso is proceso:
            particion.proceso = None
    juntar_huecos(memoria)


def juntar_huecos(memoria):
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
    return [(p.direccion, "hueco" if p.es_hueco() else p.proceso.nombre,
             p.tamano) for p in memoria]


def leer_procesos(ruta):
    procesos = []
    with open(ruta, encoding="utf-8", errors="ignore") as f:
        for numero, linea in enumerate(f, start=1):
            partes = linea.split()
            if not partes:
                continue
            if len(partes) != 4:
                print("Aviso: línea %d mal escrita, se ignora: %s"
                      % (numero, linea.strip()))
                continue
            nombre = partes[0]
            llegada, memoria, duracion = int(partes[1]), int(partes[2]), int(partes[3])
            procesos.append(Proceso(nombre, llegada, memoria, duracion))
    procesos.sort(key=lambda p: p.llegada)
    return procesos


def simular(procesos, algoritmo):
    memoria = [Particion(0, MEMORIA_TOTAL)]
    pendientes = list(procesos)
    cola = []
    en_memoria = []
    historial = []

    for p in procesos:
        p.inicio = None
        p.fin = None

    while pendientes or cola or en_memoria:
        candidatos = []
        if pendientes:
            candidatos.append(pendientes[0].llegada)
        if en_memoria:
            candidatos.append(min(p.fin for p in en_memoria))
        if not candidatos:
            break
        t = min(candidatos)
        hay_cambio = False

        for p in [p for p in en_memoria if p.fin == t]:
            liberar(memoria, p)
            en_memoria.remove(p)
            hay_cambio = True

        while pendientes and pendientes[0].llegada == t:
            p = pendientes.pop(0)
            if p.tamano > MEMORIA_TOTAL:
                print("Aviso: %s pide %d y no cabe nunca en memoria, se descarta"
                      % (p.nombre, p.memoria))
                continue
            cola.append(p)

        for p in list(cola):
            indice = algoritmo(memoria, p.tamano)
            if indice is not None:
                asignar(memoria, indice, p)
                p.inicio = t
                p.fin = t + p.duracion
                cola.remove(p)
                en_memoria.append(p)
                hay_cambio = True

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

    pestanas = ttk.Notebook(ventana)

    marco_todo = ttk.Frame(pestanas)
    lienzo = tk.Canvas(marco_todo, background="white")
    barra = ttk.Scrollbar(marco_todo, orient="vertical", command=lienzo.yview)
    lienzo.configure(yscrollcommand=barra.set)
    barra.pack(side="right", fill="y")
    lienzo.pack(side="left", fill="both", expand=True)
    pestanas.add(marco_todo, text="Evolución de la memoria")

    marco_paso = ttk.Frame(pestanas)
    lienzo_paso = tk.Canvas(marco_paso, background="white", height=330)
    lienzo_paso.pack(fill="both", expand=True)
    botones = ttk.Frame(marco_paso, padding=6)
    botones.pack()
    pestanas.add(marco_paso, text="Paso a paso")

    marco_txt = ttk.Frame(pestanas)
    caja = tk.Text(marco_txt, font=("Courier", 10), wrap="none")
    caja.pack(fill="both", expand=True)
    pestanas.add(marco_txt, text="particiones.txt")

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


if __name__ == "__main__":
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    entrada = argumentos[0] if argumentos else ""
    if "--consola" in sys.argv:
        if not entrada:
            entrada = input("Nombre del fichero de entrada: ").strip()
        menu_consola(entrada)
    else:
        lanzar_ventana(entrada)
