# Guía: documentos largos (informes, tesis, libros)

Un documento de más de cinco páginas generado de una vez tiende a los mismos
defectos. Repasa esta lista **antes de compilar** y otra vez sobre la vista previa.

## Defectos típicos y cómo evitarlos

1. **Todo en viñetas.** Las listas sirven para enumerar elementos paralelos
   (requisitos, pasos). Las ideas, argumentos y conclusiones van en párrafos.
   Regla práctica: no más de una lista por sección y nunca dos seguidas.
2. **Secciones clónicas.** Si todas las secciones son «párrafo + lista +
   tabla», el lector se aburre. Alterna prosa, una figura, una tabla, un
   recuadro `nota` o un ejemplo cuando el contenido lo pida.
3. **`\newpage` por todas partes.** Deja que LaTeX pagine. `\chapter` ya
   empieza página; usa `\clearpage` solo antes de apéndices o bibliografía.
4. **Figuras gigantes o clavadas.** Ancho entre `0.6\linewidth` y
   `0.85\linewidth`; posición `[htbp]`, nunca `[H]` salvo que sea
   imprescindible. Refiérete a ellas con `\ref`, no con «la figura de abajo».
5. **Medidas fijas.** Usa `\linewidth`, `\textwidth`, `em`; no `15cm`.
6. **Tablas que se salen.** Con texto largo, `tabularx` y columnas `X`;
   con muchas columnas, `\small` o girar con `landscape` (paquete `pdflscape`).
7. **Sangría tras una ecuación.** Si el párrafo continúa la misma frase,
   empieza la línea siguiente sin dejar línea en blanco.
8. **Viudas y huérfanas.** `meowtex` ya las penaliza; si quedan, reescribe
   una frase antes que forzar saltos.
9. **Caracteres sin escapar.** `%` corta la línea en silencio; `&` y `_`
   rompen la compilación. Revisa cifras («50 %»), URLs y nombres de archivo.
10. **Comillas rectas.** Escribe «» en español, “” en inglés (o `\enquote{}`).

## Libro

Para un libro usa la plantilla `book`: clase `book` a doble cara, con
`\frontmatter` (portada, créditos, dedicatoria, índice y prefacio con
números romanos), `\mainmatter` (partes y capítulos) y `\backmatter`. Las
cabeceras muestran el capítulo en la página par y la sección en la impar.
Pon cada capítulo en su archivo y usa `\include`, que además permite
compilar solo algunos con `\includeonly{…}`.

## Estructura recomendada

| Documento | Estructura |
|---|---|
| Informe | Resumen ejecutivo → Introducción → Análisis (2–4 secciones) → Conclusiones y recomendaciones → Anexos |
| Tesis/TFG | Portada → Resumen (y *abstract*) → Índice → Introducción → Estado del arte → Metodología → Resultados → Discusión → Conclusiones → Bibliografía → Anexos |
| Libro | Partes opcionales → capítulos de extensión parecida → índice alfabético si es técnico |

Cada sección abre con un párrafo que diga qué contiene, y cada capítulo de
tesis cierra con un párrafo de síntesis.

## Comprobación antes de entregar

- [ ] `compile.py` sin avisos de referencias o citas sin definir.
- [ ] Sin líneas fuera del margen (avisos `overfull`).
- [ ] Índice, figuras y tablas numerados y citados en el texto.
- [ ] Ninguna página casi vacía por una figura que no cabía.
- [ ] Sin texto de ejemplo de la plantilla.
