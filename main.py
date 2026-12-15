"""Calculadora básica (+, -, ×, ÷) con historial - Kivy 2.3.1 + KivyMD 1.2.0."""
import ast
import operator
import re

from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.utils import platform
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.list import MDList, OneLineListItem
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.screen import MDScreen

# En el PC simulamos el tamaño de un celular; en Android no se toca.
if platform not in ("android", "ios"):
    Window.size = (360, 640)

OPERADORES_SEGUROS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
SIMBOLO_A_OPERADOR = {"÷": "/", "×": "*", "-": "-", "+": "+"}
OPS = "+-*/"
MAX_LONGITUD = 30   # Límite de caracteres de la expresión
MAX_HISTORIAL = 50  # Cantidad máxima de operaciones guardadas

# Cada fila: (texto, tipo, peso de ancho)
FILAS = [
    [("C", "accion", 2), ("DEL", "accion", 1), ("÷", "operador", 1)],
    [("7", "numero", 1), ("8", "numero", 1), ("9", "numero", 1), ("×", "operador", 1)],
    [("4", "numero", 1), ("5", "numero", 1), ("6", "numero", 1), ("-", "operador", 1)],
    [("1", "numero", 1), ("2", "numero", 1), ("3", "numero", 1), ("+", "operador", 1)],
    [("0", "numero", 2), (".", "numero", 1), ("=", "igual", 1)],
]

KV = """
<PantallaCalculadora>:
    md_bg_color: app.theme_cls.bg_normal

    MDBoxLayout:
        orientation: "vertical"
        padding: dp(12)
        spacing: dp(12)

        # Zona de pantalla (arriba)
        MDBoxLayout:
            orientation: "vertical"
            size_hint_y: 0.32
            padding: dp(8)

            # Barra superior con el botón de historial
            MDBoxLayout:
                size_hint_y: None
                height: dp(40)

                Widget:

                MDIconButton:
                    icon: "history"
                    on_release: root.mostrar_historial()

            MDLabel:
                text: root.historial
                halign: "right"
                valign: "bottom"
                theme_text_color: "Secondary"
                font_style: "H6"

            MDLabel:
                text: root.texto_pantalla
                halign: "right"
                valign: "middle"
                # Texto más pequeño si el número es largo
                font_style: "H3" if len(root.texto_pantalla) < 10 else "H5"

        # Zona del teclado (los botones se crean desde Python)
        MDBoxLayout:
            id: teclado
            orientation: "vertical"
            spacing: dp(8)
"""


def evaluar(expresion: str):
    """Evalúa una expresión aritmética sin usar eval()."""

    def _ev(nodo):
        if isinstance(nodo, ast.Expression):
            return _ev(nodo.body)
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
            return nodo.value
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in OPERADORES_SEGUROS:
            return OPERADORES_SEGUROS[type(nodo.op)](_ev(nodo.left), _ev(nodo.right))
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
            valor = _ev(nodo.operand)
            return -valor if isinstance(nodo.op, ast.USub) else valor
        raise ValueError("Expresión no permitida")

    return _ev(ast.parse(expresion, mode="eval"))


def formatear(valor) -> str:
    """Convierte el resultado a texto limpio (sin 0.30000000000000004)."""
    if isinstance(valor, float) and (valor != valor or valor in (float("inf"), float("-inf"))):
        raise ValueError("Resultado no válido")
    valor = round(valor, 10)
    if valor == int(valor) and abs(valor) < 1e15:
        return str(int(valor))
    return f"{valor:.10f}".rstrip("0").rstrip(".")


def a_visible(expresion: str) -> str:
    """Cambia * y / por × y ÷ para mostrarlos en pantalla."""
    return expresion.replace("*", "×").replace("/", "÷")


class PantallaCalculadora(MDScreen):
    historial = StringProperty("")        # Ej.: "12+3 ="
    texto_pantalla = StringProperty("0")  # Lo que se ve en grande

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.expresion = ""
        self._recien_calculado = False
        self._mensaje = ""
        self.registro = []     # Lista de (operación, resultado)
        self._dialogo = None
        self._construir_teclado()

    # ---------- Construcción del teclado ----------
    def _construir_teclado(self):
        colores = {
            "numero": (0.20, 0.20, 0.20, 1),
            "operador": self.theme_cls.primary_color,
            "accion": (0.75, 0.25, 0.25, 1),
            "igual": (0.0, 0.60, 0.40, 1),
        }
        for fila in FILAS:
            caja = MDBoxLayout(spacing="8dp")
            for texto, tipo, peso in fila:
                caja.add_widget(
                    MDRaisedButton(
                        text=texto,
                        font_size="26sp",
                        md_bg_color=colores[tipo],
                        size_hint=(peso, 1),
                        on_release=lambda _boton, t=texto: self.pulsar(t),
                    )
                )
            self.ids.teclado.add_widget(caja)

    # ---------- Entrada de teclas ----------
    def pulsar(self, tecla: str):
        self._mensaje = ""
        if tecla == "C":
            self._limpiar()
        elif tecla == "DEL":
            self._borrar_uno()
        elif tecla == "=":
            self._calcular()
        elif tecla in SIMBOLO_A_OPERADOR:
            self._agregar_operador(SIMBOLO_A_OPERADOR[tecla])
        elif tecla == ".":
            self._agregar_punto()
        else:
            self._agregar_digito(tecla)
        self._refrescar()

    def _refrescar(self):
        self.texto_pantalla = self._mensaje or a_visible(self.expresion) or "0"

    def _ultimo_numero(self) -> str:
        return re.split(r"[+\-*/]", self.expresion)[-1]

    def _iniciar_si_recien_calculado(self):
        if self._recien_calculado:
            self.expresion = ""
            self.historial = ""
            self._recien_calculado = False

    def _agregar_digito(self, digito: str):
        self._iniciar_si_recien_calculado()
        if len(self.expresion) >= MAX_LONGITUD:
            return
        if self._ultimo_numero() == "0":  # Evita "007"
            self.expresion = self.expresion[:-1]
        self.expresion += digito

    def _agregar_punto(self):
        self._iniciar_si_recien_calculado()
        if len(self.expresion) >= MAX_LONGITUD:
            return
        ultimo = self._ultimo_numero()
        if "." in ultimo:
            return
        self.expresion += "0." if ultimo == "" else "."

    def _agregar_operador(self, op: str):
        if self._recien_calculado:  # Sigue operando con el resultado
            self._recien_calculado = False
            self.historial = ""
        if self.expresion == "":
            self.expresion = "-" if op == "-" else "0" + op
            return
        if self.expresion == "-":
            return
        if self.expresion[-1] in OPS:
            self.expresion = self.expresion[:-1] + op  # Cambia el operador
        elif len(self.expresion) < MAX_LONGITUD:
            self.expresion += op

    def _limpiar(self):
        self.expresion = ""
        self.historial = ""
        self._recien_calculado = False

    def _borrar_uno(self):
        if self._recien_calculado:
            self._limpiar()
        else:
            self.expresion = self.expresion[:-1]

    def _calcular(self):
        if self._recien_calculado:
            return
        expr = self.expresion
        while expr and expr[-1] in OPS:  # Quita operador final ("5+" -> "5")
            expr = expr[:-1]
        if not expr:
            return
        try:
            valor = formatear(evaluar(expr))
        except ZeroDivisionError:
            self._mensaje = "No se puede dividir entre 0"
            self._limpiar()
            return
        except (ValueError, SyntaxError, OverflowError):
            self._mensaje = "Error"
            self._limpiar()
            return
        visible = a_visible(expr)
        self.historial = visible + " ="
        self.expresion = valor
        self._recien_calculado = True
        # Guardar en el historial (se descartan las más antiguas)
        self.registro.append((visible, valor))
        if len(self.registro) > MAX_HISTORIAL:
            self.registro.pop(0)

    # ---------- Historial ----------
    def mostrar_historial(self):
        lista = MDList()
        if not self.registro:
            lista.add_widget(OneLineListItem(text="Aún no hay operaciones"))
        else:
            # La más reciente primero
            for operacion, resultado in reversed(self.registro):
                lista.add_widget(
                    OneLineListItem(
                        text=f"{operacion} = {resultado}",
                        on_release=lambda _item, r=resultado: self._usar_resultado(r),
                    )
                )

        scroll = MDScrollView()
        scroll.add_widget(lista)
        contenido = MDBoxLayout(size_hint_y=None, height="300dp")
        contenido.add_widget(scroll)

        self._dialogo = MDDialog(
            title="Historial",
            type="custom",
            content_cls=contenido,
            buttons=[
                MDFlatButton(text="BORRAR", on_release=self._borrar_historial),
                MDFlatButton(text="CERRAR", on_release=lambda *_: self._dialogo.dismiss()),
            ],
        )
        self._dialogo.open()

    def _usar_resultado(self, resultado: str):
        """Al tocar una operación del historial, su resultado vuelve a la pantalla."""
        if self._dialogo:
            self._dialogo.dismiss()
        self._limpiar()
        self._mensaje = ""
        self.expresion = resultado
        self._refrescar()

    def _borrar_historial(self, *_args):
        self.registro.clear()
        if self._dialogo:
            self._dialogo.dismiss()


class CalculadoraApp(MDApp):
    def build(self):
        self.title = "Calculadora"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Teal"
        Builder.load_string(KV)
        return PantallaCalculadora()


if __name__ == "__main__":
    CalculadoraApp().run()
