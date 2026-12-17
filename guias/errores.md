# Guía: depurar errores de compilación

`compilar.py --json` ya traduce los errores más comunes. Esta guía es para
cuando la explicación no basta.

## Método

1. Arregla **solo el primer error**. Los demás suelen ser consecuencia.
2. Mira la línea indicada **y la anterior**: muchos errores (una llave sin
   cerrar, un entorno sin `\end`) se detectan más tarde de donde están.
3. Si no lo encuentras, divide: comenta la mitad del cuerpo con
   `\iffalse ... \fi`, compila, y repite en la mitad que falla.
4. Borra los auxiliares si el error persiste tras corregirlo:
   compila con `--limpiar` y vuelve a compilar (un `.aux` dañado repite errores antiguos).

## Errores frecuentes

| Mensaje | Causa habitual | Arreglo |
|---|---|---|
| `Undefined control sequence` | Comando mal escrito o paquete sin cargar | Corrige el nombre o añade el `\usepackage` |
| `Missing $ inserted` | `_`, `^` o un símbolo matemático en texto | Escapa (`\_`) o pon el trozo entre `\( \)` |
| `Missing } inserted` / `Extra }` | Llaves desparejadas | Cuenta llaves en la línea y la anterior |
| `Environment X undefined` | Falta el paquete o el nombre está mal | Revisa `docs/referencia.md` |
| `\begin{X} ended by \end{Y}` | Entornos cruzados | Cierra en orden inverso al que abriste |
| `File X.sty not found` | Paquete no instalado | Instálalo o usa una alternativa |
| `Misplaced alignment tab character &` | `&` en texto normal | Escribe `\&` |
| `There's no line here to end` | `\\` tras un párrafo vacío o al inicio | Quita el `\\` o usa `\par` |
| `Too many unprocessed floats` | Demasiadas figuras seguidas | Intercala texto o `\clearpage` |
| `Dimension too large` | Escala o coordenada enorme en TikZ/pgfplots | Revisa datos y unidades |
| `Unicode character X not set up` | pdfLaTeX con un carácter que no conoce | `compilar.py` reintenta con XeLaTeX; si persiste, cambia el carácter |
| `Option clash for package X` | Paquete cargado dos veces con opciones distintas | Carga una vez con todas las opciones |

## Fallos silenciosos (compila pero sale mal)

- **Texto desaparecido tras un `%`:** el resto de la línea es comentario.
- **Referencias `??`:** faltan pasadas (el compilador las hace) o la etiqueta
  está mal escrita. Mira `avisos`.
- **Figura en otra página:** es un flotante; está bien salvo que quede muy lejos.
- **Acentos raros en la bibliografía:** `.bib` no está en UTF-8.
- **Cuadros vacíos en vez de letras:** la fuente no tiene esos caracteres.
  El aviso `glifo` lo indica; usa `fuente=` con una fuente que los cubra.
- **Guiones de más o de menos:** `-` guion, `--` rango (2020--2024), `---` raya.
