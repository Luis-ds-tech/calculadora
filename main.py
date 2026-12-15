import ast
import operator

from kivy.uix.gridlayout import GridLayout
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDFillRoundFlatButton, MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, TwoLineListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView


OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def calcular_expresion(expr: str) -> str:
    """Evalúa únicamente operaciones aritméticas básicas, sin usar eval()."""
    if not expr.strip():
        return "0"

    nodo = ast.parse(expr, mode="eval").body

    def evaluar(nodo_actual):
        if (
            isinstance(nodo_actual, ast.Constant)
            and type(nodo_actual.value) in (int, float)
        ):
            return nodo_actual.value

        if isinstance(nodo_actual, ast.BinOp) and type(nodo_actual.op) in OPERADORES:
            izquierda = evaluar(nodo_actual.left)
            derecha = evaluar(nodo_actual.right)

            if isinstance(nodo_actual.op, ast.Div) and derecha == 0:
                raise ZeroDivisionError("División entre cero")

            return OPERADORES[type(nodo_actual.op)](izquierda, derecha)

        if isinstance(nodo_actual, ast.UnaryOp) and type(nodo_actual.op) in OPERADORES:
            return OPERADORES[type(nodo_actual.op)](evaluar(nodo_actual.operand))

        raise ValueError("Expresión no válida")

    resultado = evaluar(nodo)

    if isinstance(resultado, float):
        if resultado.is_integer():
            return str(int(resultado))
        return str(round(resultado, 8))

    return str(resultado)


class CalculadoraApp(MDApp):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Teal"
        self.historial = []
        self.nuevo_numero = False

        pantalla = MDScreen()
        contenedor = MDBoxLayout(
            orientation="vertical",
            padding="16dp",
            spacing="12dp",
        )

        cabecera_historial = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height="40dp",
        )

        cabecera_historial.add_widget(
            MDLabel(
                text="Historial",
                font_style="Subtitle1",
                valign="center",
            )
        )

        boton_limpiar = MDFlatButton(
            text="Borrar historial",
            on_release=self.limpiar_historial,
        )
        cabecera_historial.add_widget(boton_limpiar)
        contenedor.add_widget(cabecera_historial)

        scroll = MDScrollView(size_hint_y=0.22)
        self.lista_historial = MDList()
        scroll.add_widget(self.lista_historial)
        contenedor.add_widget(scroll)

        self.display = MDLabel(
            text="0",
            halign="right",
            valign="bottom",
            font_style="H3",
            size_hint_y=0.25,
        )
        contenedor.add_widget(self.display)

        grilla = GridLayout(
            cols=4,
            spacing="10dp",
            size_hint_y=0.75,
        )

        botones = [
            "AC", "DEL", "/", "*",
            "7", "8", "9", "-",
            "4", "5", "6", "+",
            "1", "2", "3", "=",
            "0", ".", "", "",
        ]

        for texto in botones:
            if not texto:
                grilla.add_widget(MDBoxLayout())
                continue

            if texto == "=":
                boton = MDFillRoundFlatButton(
                    text=texto,
                    size_hint=(1, 1),
                )
            elif texto in ("AC", "DEL", "/", "*", "-", "+"):
                boton = MDRaisedButton(
                    text=texto,
                    size_hint=(1, 1),
                )
            else:
                boton = MDFlatButton(
                    text=texto,
                    size_hint=(1, 1),
                )

            boton.bind(on_release=self.al_pulsar_boton)
            grilla.add_widget(boton)

        contenedor.add_widget(grilla)
        pantalla.add_widget(contenedor)
        return pantalla

    def agregar_al_historial(self, expresion: str, resultado: str):
        self.historial.append((expresion, resultado))

        item = TwoLineListItem(
            text=f"= {resultado}",
            secondary_text=expresion,
        )
        item.bind(
            on_release=lambda instancia, valor=resultado: self.cargar_resultado(valor)
        )
        self.lista_historial.add_widget(item, index=0)

    def cargar_resultado(self, valor: str):
        self.display.text = valor
        self.nuevo_numero = True

    def limpiar_historial(self, *args):
        self.historial.clear()
        self.lista_historial.clear_widgets()

    def al_pulsar_boton(self, instancia):
        texto = instancia.text
        actual = self.display.text

        if texto == "AC":
            self.display.text = "0"
            self.nuevo_numero = False
            return

        if texto == "DEL":
            if self.nuevo_numero or actual in ("Error", "Error: /0"):
                self.display.text = "0"
                self.nuevo_numero = False
            else:
                self.display.text = actual[:-1] if len(actual) > 1 else "0"
            return

        if texto == "=":
            try:
                resultado = calcular_expresion(actual)
                if resultado != actual:
                    self.agregar_al_historial(actual, resultado)
                self.display.text = resultado
            except ZeroDivisionError:
                self.display.text = "Error: /0"
            except (SyntaxError, ValueError, TypeError, OverflowError):
                self.display.text = "Error"
            self.nuevo_numero = True
            return

        es_operador = texto in ("+", "-", "*", "/")

        if self.nuevo_numero and not es_operador:
            self.display.text = "0." if texto == "." else texto
            self.nuevo_numero = False
            return

        if actual in ("Error", "Error: /0"):
            self.display.text = texto if not es_operador else "0" + texto
            self.nuevo_numero = False
            return

        if actual == "0" and not es_operador and texto != ".":
            self.display.text = texto
        else:
            self.display.text = actual + texto


if __name__ == "__main__":
    CalculadoraApp().run()
