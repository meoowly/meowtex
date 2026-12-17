# De escaneos, fotos o manuscritos a LaTeX

Para apuntes a mano, fotos de una pizarra, PDF escaneados o documentos en
papel que hay que pasar a LaTeX. Tú lees las imágenes; los scripts preparan
las páginas, reparten el trabajo en lotes y llevan la cuenta de lo que falta.

## 1. Preparar

```bash
python3 <skill>/scripts/transcribe.py preparar apuntes.pdf --perfil apuntes --mitades
python3 <skill>/scripts/transcribe.py preparar foto1.jpg foto2.jpg --perfil general --idioma en
```

| Perfil | Para | Lote |
|---|---|---|
| `general` | Texto impreso o mecanografiado | 5 páginas |
| `apuntes` | Apuntes a mano, pizarras | 3 |
| `matematicas` | Ejercicios, demostraciones, fórmulas | 3 |
| `empresa` | Informes, facturas, tablas con cifras | 5 |
| `legal` | Contratos, actas, escrituras: texto literal | 4 |

- `--mitades` (manuscritos y letra pequeña) guarda también la mitad superior e
  inferior de cada página (`pNNNa`, `pNNNb`) a la misma resolución: míralas en
  vez de la página entera.
- `--dpi 200` si la letra es muy pequeña; `--gris` reduce el tamaño de las
  imágenes de documentos en blanco y negro.
- Si el PDF tiene texto digital, se guarda en `pages/pNNN.txt`. Úsalo como
  borrador, pero compara siempre con la imagen: fórmulas, tablas y acentos
  suelen salir mal en esa capa.

Crea `<nombre>-latex/` con `pages/`, `parts/batch-NN.tex` (uno por lote, con
las reglas del perfil y la lista de imágenes), `main.tex` y `manifest.json`.

## 2. Transcribir lote a lote

```bash
python3 <skill>/scripts/transcribe.py estado apuntes-latex
```

dice el siguiente lote y sus imágenes. Para cada lote:

1. Mira las imágenes del lote (las mitades, si las hay) y lee las reglas que
   hay al principio de `parts/batch-NN.tex`.
2. Escribe la transcripción en ese archivo, debajo de cada
   `\paginaoriginal{n}`. Borra la línea `% meowtex: pendiente` al terminar.
3. Compila de vez en cuando (`compile.py main.tex`) para no acumular errores.

No hagas más de un lote por paso: con muchas páginas a la vez se pierden
detalles. Si la persona tiene prisa, dile cuántos lotes son y ve avisando.

### Reglas para todos los perfiles

- **Fidelidad:** transcribe lo que hay. No resumas, no completes, no
  «corrijas» cifras ni pasos de un cálculo. Si algo parece un error del
  original, transcríbelo y añade `\notatranscripcion{¿error en el original?}`.
- **Dudas:** `\dudoso{texto}` para una lectura insegura; `\ilegible` o
  `\ilegible[conjetura]` para lo que no se puede leer. Mejor marcar de más que
  inventar.
- **Estructura:** títulos → `\section`; listas → `itemize`/`enumerate`;
  recuadros → `nota`/`aviso`; tablas → `booktabs`; notas al pie del original →
  `\footnote`.
- **Figuras:** si el original tiene un dibujo o una foto, recórtala de la
  página y enlázala:

  ```bash
  pdftoppm -r 200 -f 3 -l 3 -x 300 -y 900 -W 1000 -H 700 -png -singlefile original.pdf figuras/fig3
  ```

  (coordenadas en píxeles a esos ppp). Un diagrama sencillo (flujo, árbol,
  grafo) puede rehacerse con `meowtex-diagrams`: ver `guides/diagrams.md`.
- **Tachado:** se omite; si importa (un acta, un contrato), `\tachado{…}`.
- **Firmas y sellos:** `[Firma]`, `[Sello: texto]`. Nunca los reproduzcas.

## 3. Revisar y entregar

1. `transcribe.py estado` debe decir que no queda ningún lote.
2. Compila la versión de trabajo y mira la vista previa junto a las imágenes
   originales, página a página (las notas «Pág. n» del margen ayudan).
3. `review.py main.tex` lista cada `\dudoso` e `\ilegible` sin resolver.
   Resuelve los que puedas mirando otra vez la imagen y enseña el resto a la
   persona: es quien puede leer su letra.
4. En `empresa`, comprueba que los totales de las tablas suman.
5. Versión final, sin marcas:

   ```bash
   python3 <skill>/scripts/compile.py main.tex --definir limpio --nombre final
   ```

Entrega `final.pdf` y la carpeta con el `.tex`. Di cuántas lecturas dudosas
quedan y dónde, si quedan.
