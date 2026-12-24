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
-- Box names -> meowtex environments
local BOXES = { note = "note", warning = "warning", important = "warning", caution = "warning",
  tip = "tip", idea = "tip" }
-- Theorem-like divs -> meowtex-math environments
local MATH = { theorem = "theorem", lemma = "lemma", proposition = "proposition",
  corollary = "corollary", definition = "definition", example = "example",
  exercise = "exercise", remark = "remark", proof = "proof", solution = "solution" }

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
      raw("% meowTeX: mermaid diagram kept as text; save it as a .mmd file and use \\externaldiagram."),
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

-- A backslash followed by letters is raw TeX for pandoc, so a Windows path
-- (C:\Users\ana) or a regex (\d+) would reach LaTeX as unknown commands.
-- Only commands that make sense alone in running text stay as TeX.
local BARE = {}
for name in ([[newpage clearpage pagebreak linebreak newline par noindent
  bigskip medskip smallskip hfill vfill quad qquad ldots dots today LaTeX TeX
  tableofcontents listoffigures listoftables appendix maketitle centering
  printbibliography frontmatter mainmatter backmatter tiny scriptsize
  footnotesize small normalsize large Large LARGE huge Huge]]):gmatch("%a+") do
  BARE[name] = true
end

function RawInline(el)
  if el.format ~= "tex" and el.format ~= "latex" then return nil end
  local text, space = el.text:match("^(.-)(%s*)$")
  local covered, unknown = 0, false
  for whole, name in text:gmatch("(\\(%a+))") do
    covered = covered + #whole
    if not BARE[name] then unknown = true end
  end
  if not unknown or covered ~= #text then return nil end
  if space ~= "" then return { pandoc.Str(text), pandoc.Space() } end
  return pandoc.Str(text)
end

-- Headings numbered by hand ("1. Scope", "2.1 Results"): LaTeX numbers them
-- itself, so the typed number goes when most headings carry one.
local function numbered_by_hand(h)
  local first, second = h.content[1], h.content[2]
  if not (first and first.t == "Str" and second and second.t == "Space") then return false end
  return first.text:match("^%d+%.[%d%.]*$") ~= nil or first.text:match("^%d+%)$") ~= nil
end

-- convert.py passes two settings as metadata:
--   meowtex-title   the only level-1 heading is the title of the document
--   meowtex-shift   levels to add to every other heading (negative: promote)
-- pandoc's own --shift-heading-level-by only lifts a title that is the very
-- first block, and web pages or Word files keep it inside a div.
function Pandoc(doc)
  local total, numbered = 0, 0
  doc:walk({ Header = function(h)
    total = total + 1
    if numbered_by_hand(h) then numbered = numbered + 1 end
  end })
  local strip = numbered >= 2 and numbered * 2 >= total
  local lift = doc.meta["meowtex-title"] ~= nil
  local shift = tonumber(pandoc.utils.stringify(doc.meta["meowtex-shift"] or "0")) or 0
  doc.meta["meowtex-title"], doc.meta["meowtex-shift"] = nil, nil
  if not (strip or lift or shift ~= 0) then return doc end
  local title
  doc = doc:walk({ Header = function(h)
    if strip and numbered_by_hand(h) then
      h.content:remove(1)
      h.content:remove(1)
    end
    if lift and h.level == 1 and not title then
      title = h.content
      return {}
    end
    h.level = math.max(1, h.level + shift)
    return h
  end })
  if title then doc.meta.title = pandoc.MetaInlines(title) end
  return doc
end

-- Images without an explicit size: natural size, shrunk to the line width
-- when wider (\mtxfit is defined in the preamble convert.py writes).
function Image(el)
  if el.attributes["width"] or el.attributes["height"] then return nil end
  return pandoc.RawInline("latex", "\\mtxfit{\\includegraphics{" .. el.src .. "}}")
end
