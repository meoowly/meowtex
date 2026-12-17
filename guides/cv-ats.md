# Guía: CV aptos para ATS

Un ATS (*applicant tracking system*) convierte el PDF en texto plano y lo
reparte en campos: contacto, experiencia, formación, competencias. Si el
texto sale desordenado o con caracteres raros, el CV se descarta antes de
que lo lea una persona. Las plantillas `cv-ats*` ya resuelven la parte
técnica; esta guía trata del contenido.

## Elegir plantilla

| Situación | Plantilla | Orden de secciones |
|---|---|---|
| Profesional con experiencia | `cv-ats` | Perfil → Experiencia → Formación → Competencias → Idiomas |
| Estudiante o recién titulado | `cv-ats-junior` | Perfil → Formación → Proyectos → Experiencia → Competencias |
| EE. UU. o Canadá, en inglés | `cv-ats-en` | Summary → Core Competencies → Experience → Education → Technical Skills |
| Para entregar en mano | `cv` | Libre, diseño a dos columnas (no apto para ATS) |

En EE. UU. y Canadá: sin foto, sin fecha de nacimiento, sin estado civil y
en papel carta (`papel=carta`). En Europa la foto es opcional; en un CV ATS,
omítela.

## Reglas técnicas (ya aplicadas por `ats`)

- Una sola columna, orden de lectura natural.
- Texto extraíble: fuentes incrustadas con mapa Unicode, sin ligaduras.
- Sin iconos, sin tablas para maquetar, sin texto en imágenes.
- Fechas en cada entrada, en formato homogéneo (`01/2022 -- 03/2024` o `Jan 2022 -- Mar 2024`).

## Títulos de sección

Usa nombres estándar; el ATS los busca literalmente.

| es | en | pt | fr | de |
|---|---|---|---|---|
| Experiencia profesional | Experience | Experiência profissional | Expérience professionnelle | Berufserfahrung |
| Formación | Education | Formação | Formation | Ausbildung |
| Competencias | Skills | Competências | Compétences | Kenntnisse |
| Idiomas | Languages | Idiomas | Langues | Sprachen |
| Proyectos | Projects | Projetos | Projets | Projekte |
| Certificaciones | Certifications | Certificações | Certifications | Zertifikate |

Evita títulos creativos («Mi viaje», «Lo que sé hacer»).

## Redactar logros

Cada viñeta: **verbo de acción + qué hiciste + resultado medible**.

- Débil: «Responsable de la base de datos de clientes».
- Bien: «Migré la base de clientes a PostgreSQL y reduje el tiempo de consulta un 40 %».

Verbos útiles: *dirigí, diseñé, implanté, automaticé, reduje, aumenté,
negocié, formé, coordiné, lancé* (en: *led, designed, built, automated,
reduced, increased, negotiated, trained, launched*).

Si la persona no da cifras, no las inventes: pregunta por volumen, plazo,
equipo o resultado, o deja el logro sin cifra.

## Palabras clave de una oferta

1. Compila y ejecuta `check_ats.py cv.pdf --oferta oferta.txt --json`.
2. Revisa `palabras_clave.faltan`.
3. Incorpora **solo las que sean ciertas** para esa persona, con la misma
   forma que en la oferta (si pide «Power BI», escribe «Power BI»).
4. Colócalas donde tengan contexto: en un logro mejor que en una lista suelta.

Nunca añadas herramientas, títulos o experiencia que la persona no tenga.

## Longitud

1 página hasta unos 5 años de experiencia; 2 como máximo después. Si no
cabe: recorta viñetas antiguas, une puestos cortos, quita competencias
obvias («Microsoft Office», «trabajo en equipo»).

## Antes de entregar

- [ ] `check_ats.py` sin errores y puntuación ≥ 90.
- [ ] Contacto completo: nombre, correo, teléfono, ciudad, LinkedIn si lo hay.
- [ ] Todas las entradas tienen fechas.
- [ ] Sin texto de ejemplo de la plantilla.
- [ ] Número de páginas correcto en la vista previa.

## CV académico y carta de presentación

- **`cv-academic`** es para plazas docentes, de investigación y
  convocatorias: no tiene límite de páginas y el orden es puestos,
  formación, publicaciones, proyectos, docencia, ponencias y gestión. Pon tu
  nombre tal como aparece en las publicaciones con `\yo{Apellido, N.}` y
  saldrá en negrita en cada `\cvpub`. No es para portales de empleo con ATS.
- **`cover-letter`** usa la misma cabecera y paleta que el CV
  (`membrete=cv`, `color=oceano`). Una página, cuatro párrafos: el puesto y
  dónde lo viste, lo que aportas con uno o dos resultados medibles, por qué
  esa empresa y la disponibilidad para una entrevista. Nunca inventes logros:
  usa solo los del CV de la persona.
