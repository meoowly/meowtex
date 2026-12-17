-- meowtex-pandoc.lua — Pandoc Lua filter used by scripts/convertir.py.
-- Maps Markdown and Word constructs to meowTeX environments:
--   fenced code blocks       -> codigo / terminal / salida / codigotexto
--   GitHub alerts ([!NOTE])  -> nota / idea / aviso boxes
--   ::: nota / aviso / idea  -> the same boxes (fenced divs)
--   ::: teorema, definicion, ejemplo, ... -> meowtex-mate environments
--   ```mermaid               -> left as plain code with a warning comment

-- Fenced-code language names -> listings / meowtex-codigo language names.
local LENGUAJES = {
  python = "Python", py = "Python", python3 = "Python",
  javascript = "JavaScript", js = "JavaScript", jsx = "JavaScript", node = "JavaScript",
  typescript = "TypeScript", ts = "TypeScript", tsx = "TypeScript",
  java = "Java", kotlin = "Kotlin", kt = "Kotlin", swift = "Swift",
  c = "C", h = "C", ["c++"] = "C++", cpp = "C++", cxx = "C++", hpp = "C++",
  cs = "[Sharp]C", csharp = "[Sharp]C", go = "Go", golang = "Go",
  rust = "Rust", rs = "Rust", ruby = "Ruby", rb = "Ruby", php = "PHP",
  r = "R", matlab = "Matlab", octave = "Octave",
  sql = "SQL", mysql = "SQL", postgresql = "SQL", sqlite = "SQL",
  bash = "bash", sh = "bash", shell = "bash", zsh = "bash",
  html = "HTML", xml = "XML", svg = "XML", json = "JSON", yaml = "YAML", yml = "YAML",
  haskell = "Haskell", hs = "Haskell", lua = "Lua", perl = "Perl",
  tex = "[LaTeX]TeX", latex = "[LaTeX]TeX", make = "make", makefile = "make",
  fortran = "Fortran", pascal = "Pascal", scala = "Scala", lisp = "Lisp",
  prolog = "Prolog", erlang = "erlang", ocaml = "ML", vhdl = "VHDL", verilog = "Verilog",
  assembly = "[x86masm]Assembler", asm = "[x86masm]Assembler",
}
local TERMINAL = { console = true, terminal = true, ["shell-session"] = true, shellsession = true }
local SALIDA = { output = true, salida = true, out = true }
local CAJAS = { nota = "nota", note = "nota", aviso = "aviso", warning = "aviso",
  important = "aviso", caution = "aviso", idea = "idea", tip = "idea" }
local MATE = { teorema = true, lema = true, proposicion = true, corolario = true,
  definicion = true, ejemplo = true, ejercicio = true, observacion = true,
  demostracion = true, solucion = true }

local function raw(s) return pandoc.RawBlock("latex", s) end

function CodeBlock(el)
  local lang = el.classes[1] and el.classes[1]:lower() or nil
  local code = el.text
  if lang and LENGUAJES[lang] then
    return raw("\\begin{codigo}{" .. LENGUAJES[lang] .. "}\n" .. code .. "\n\\end{codigo}")
  elseif lang and TERMINAL[lang] then
    return raw("\\begin{terminal}\n" .. code .. "\n\\end{terminal}")
  elseif lang and SALIDA[lang] then
    return raw("\\begin{salida}\n" .. code .. "\n\\end{salida}")
  elseif lang == "mermaid" then
    return {
      raw("% meowTeX: mermaid diagram kept as text; redraw it with meowtex-diagramas."),
      raw("\\begin{codigotexto}\n" .. code .. "\n\\end{codigotexto}") }
  else
    return raw("\\begin{codigotexto}\n" .. code .. "\n\\end{codigotexto}")
  end
end

-- GitHub-style alerts: > [!NOTE] ... ; also > **Nota:** is left alone.
function BlockQuote(el)
  local first = el.content[1]
  if first and (first.t == "Para" or first.t == "Plain") and first.content[1]
     and first.content[1].t == "Str" then
    local tipo = first.content[1].text:match("^%[!(%a+)%]$")
    local caja = tipo and CAJAS[tipo:lower()]
    if caja then
      local resto = pandoc.List(first.content)
      resto:remove(1)
      while resto[1] and (resto[1].t == "SoftBreak" or resto[1].t == "LineBreak"
                          or resto[1].t == "Space") do
        resto:remove(1)
      end
      local bloques = pandoc.List({})
      if #resto > 0 then bloques:insert(pandoc.Para(resto)) end
      for i = 2, #el.content do bloques:insert(el.content[i]) end
      local out = pandoc.List({ raw("\\begin{" .. caja .. "}") })
      out:extend(bloques)
      out:insert(raw("\\end{" .. caja .. "}"))
      return out
    end
  end
end

-- Fenced divs: ::: nota  /  ::: {.teorema title="Pitágoras"}
function Div(el)
  local clase = el.classes[1] and el.classes[1]:lower() or nil
  if not clase then return nil end
  local entorno = CAJAS[clase] or (MATE[clase] and clase) or nil
  if not entorno then return nil end
  local titulo = el.attributes["title"] or el.attributes["titulo"]
  local inicio = "\\begin{" .. entorno .. "}"
  if titulo then inicio = inicio .. "[" .. titulo .. "]" end
  local out = pandoc.List({ raw(inicio) })
  out:extend(el.content)
  out:insert(raw("\\end{" .. entorno .. "}"))
  return out
end

-- Images without an explicit size: natural size, shrunk to the line width
-- when wider (\mtxajustar is defined in the preamble convertir.py writes).
function Image(el)
  if el.attributes["width"] or el.attributes["height"] then return nil end
  return pandoc.RawInline("latex", "\\mtxajustar{\\includegraphics{" .. el.src .. "}}")
end
