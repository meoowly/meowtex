-- meowtex-pandoc.lua — Pandoc Lua filter used by scripts/convert.py.
-- Maps Markdown and Word constructs to meowTeX environments:
--   fenced code blocks       -> code / terminal / codeoutput / codetext
--   GitHub alerts ([!NOTE])  -> note / tip / warning boxes
--   ::: note / warning / tip -> the same boxes (fenced divs)
--   ::: theorem, definition, example, ... -> meowtex-math environments
--   ```mermaid               -> left as plain code with a warning comment

-- Fenced-code language names -> listings / meowtex-code language names.
local LANGUAGES = {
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
local OUTPUT = { output = true, salida = true, out = true }
-- Box names, also in Spanish and Portuguese, -> meowtex environments
local BOXES = { note = "note", nota = "note", warning = "warning", aviso = "warning",
  important = "warning", caution = "warning", tip = "tip", idea = "tip" }
-- Theorem-like divs (English, Spanish and Portuguese names) -> meowtex-math environments
local MATH = { theorem = "theorem", teorema = "theorem", lemma = "lemma", lema = "lemma",
  proposition = "proposition", proposicion = "proposition", proposicao = "proposition",
  corollary = "corollary", corolario = "corollary", definition = "definition",
  definicion = "definition", definicao = "definition", example = "example", ejemplo = "example",
  exemplo = "example", exercise = "exercise", ejercicio = "exercise", exercicio = "exercise",
  remark = "remark", observacion = "remark", observacao = "remark", proof = "proof",
  demostracion = "proof", demonstracao = "proof", solution = "solution", solucion = "solution",
  solucao = "solution" }

local function raw(s) return pandoc.RawBlock("latex", s) end

function CodeBlock(el)
  local lang = el.classes[1] and el.classes[1]:lower() or nil
  local code = el.text
  if lang and LANGUAGES[lang] then
    return raw("\\begin{code}{" .. LANGUAGES[lang] .. "}\n" .. code .. "\n\\end{code}")
  elseif lang and TERMINAL[lang] then
    return raw("\\begin{terminal}\n" .. code .. "\n\\end{terminal}")
  elseif lang and OUTPUT[lang] then
    return raw("\\begin{codeoutput}\n" .. code .. "\n\\end{codeoutput}")
  elseif lang == "mermaid" then
    return {
      raw("% meowTeX: mermaid diagram kept as text; redraw it with meowtex-diagrams."),
      raw("\\begin{codetext}\n" .. code .. "\n\\end{codetext}") }
  else
    return raw("\\begin{codetext}\n" .. code .. "\n\\end{codetext}")
  end
end

-- GitHub-style alerts: > [!NOTE] ... ; also > **Nota:** is left alone.
function BlockQuote(el)
  local first = el.content[1]
  if first and (first.t == "Para" or first.t == "Plain") and first.content[1]
     and first.content[1].t == "Str" then
    local kind = first.content[1].text:match("^%[!(%a+)%]$")
    local box = kind and BOXES[kind:lower()]
    if box then
      local rest = pandoc.List(first.content)
      rest:remove(1)
      while rest[1] and (rest[1].t == "SoftBreak" or rest[1].t == "LineBreak"
                          or rest[1].t == "Space") do
        rest:remove(1)
      end
      local blocks = pandoc.List({})
      if #rest > 0 then blocks:insert(pandoc.Para(rest)) end
      for i = 2, #el.content do blocks:insert(el.content[i]) end
      local out = pandoc.List({ raw("\\begin{" .. box .. "}") })
      out:extend(blocks)
      out:insert(raw("\\end{" .. box .. "}"))
      return out
    end
  end
end

-- Fenced divs: ::: note  /  ::: {.theorem title="Pythagoras"}
function Div(el)
  local class = el.classes[1] and el.classes[1]:lower() or nil
  if not class then return nil end
  local env = BOXES[class] or MATH[class]
  if not env then return nil end
  local title = el.attributes["title"] or el.attributes["titulo"]
  local start = "\\begin{" .. env .. "}"
  if title then start = start .. "[" .. title .. "]" end
  local out = pandoc.List({ raw(start) })
  out:extend(el.content)
  out:insert(raw("\\end{" .. env .. "}"))
  return out
end

-- Images without an explicit size: natural size, shrunk to the line width
-- when wider (\mtxfit is defined in the preamble convert.py writes).
function Image(el)
  if el.attributes["width"] or el.attributes["height"] then return nil end
  return pandoc.RawInline("latex", "\\mtxfit{\\includegraphics{" .. el.src .. "}}")
end
