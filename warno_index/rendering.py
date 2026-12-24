"""Render the searchable and filterable static HTML index."""

import datetime as dt
import html

from .steam_content import steam_summary_html

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WARNO Devblogs Index</title>
<style>
 :root{color-scheme:dark;--bg:#0a0d12;--panel:#0e1218;--panel-alt:#12161d;--border:rgba(255,255,255,.08);--border-strong:rgba(255,255,255,.16);--text:#e8e8e8;--soft:#c7c5c0;--muted:#a7a5a0;--accent:#c8941e;--accent-hi:#f0c45a}
*{box-sizing:border-box}
body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:var(--text);background:radial-gradient(120% 80% at 50% 0%,rgba(40,52,66,.3),transparent 55%),var(--bg);min-height:100vh}
h1{margin-bottom:.2rem;color:var(--accent-hi);letter-spacing:.025em}.muted{color:var(--muted)}.controls{display:grid;gap:.8rem;margin:1.5rem 0}
.search-controls{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(9rem,.6fr);gap:.7rem;align-items:start}
.tag-search-controls{width:min(100%,24rem)}
.tag-controls{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.7rem;align-items:start}
.selected-tags-controls{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.8rem;align-items:center}
input,select,button{font:inherit;padding:.55rem .7rem;color:var(--text);background:var(--panel);border:1px solid var(--border-strong);border-radius:4px;accent-color:var(--accent)}
input::placeholder{color:var(--muted)}input:focus,select:focus,button:focus{outline:2px solid var(--accent);outline-offset:1px}button{cursor:pointer}button:hover{border-color:var(--accent);color:var(--accent-hi)}
.search-controls>input,.search-controls>select,.tag-search-controls>input{width:100%;min-width:0}
.tag-group{display:flex;min-width:0;flex-direction:column;gap:.25rem;color:var(--muted);font-size:.85rem}.tag-group select{width:100%;font-size:.9rem}
.selected-tags{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;color:var(--muted);min-height:2.4rem}
.selected-tags strong{color:var(--soft);font-size:.9rem;margin-right:.2rem}
.selected-tag{border:1px solid rgba(200,148,30,.3);border-radius:3px;background:rgba(200,148,30,.12);padding:.15rem .5rem;color:var(--soft);font-size:.85rem}
.selected-tag>button{margin-left:.3rem;padding:0 .15rem;border:0;background:transparent;color:var(--accent-hi);font-size:1rem;line-height:1;vertical-align:baseline}
.selected-tags-controls>button{white-space:nowrap}
.card{background:var(--panel);border:1px solid var(--border);border-radius:4px;padding:1rem;margin:.75rem 0}.card:hover{border-color:rgba(200,148,30,.45)}.card h2{font-size:1.15rem;margin:0 0 .4rem}
.card h2 a,.summary a{color:var(--accent-hi);text-decoration:none}.card h2 a:hover,.summary a:hover{text-decoration:underline}
.tags{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.6rem}.tag{background:rgba(200,148,30,.12);border:1px solid rgba(200,148,30,.22);color:var(--soft);border-radius:3px;padding:.1rem .55rem;font-size:.85rem}
.summary img,.summary video{max-width:100%;max-height:180px;height:auto;object-fit:contain;vertical-align:middle}.summary blockquote{margin:.5rem 0;padding-left:.8rem;border-left:3px solid rgba(200,148,30,.55)}
.hidden{display:none}a{color:var(--accent-hi)}
.notice{margin:0 0 .4rem;color:var(--muted);font-size:.75rem;letter-spacing:.08em;text-transform:uppercase}
@media(max-width:800px){.tag-controls{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
@media(max-width:540px){.search-controls,.tag-controls,.selected-tags-controls{grid-template-columns:minmax(0,1fr)}.selected-tags-controls>button{justify-self:start}}
</style>
<h1>WARNO Devblogs Index</h1>
<p class="notice">Unofficial fan-made project; not affiliated with Eugen Systems.</p>
<p class="muted">Generated __GENERATED__. Filter by title, division, article type, or DLC.</p>
<div class="controls">
  <div class="search-controls">
    <input id="q" type="search" placeholder="Search title and tags">
    <select id="type">
      <option value="">All types</option>
      <option>patchlog</option>
      <option>news</option>
    </select>
  </div>
  <div class="tag-search-controls">
    <input id="tagSearch" type="search" placeholder="Find a tag">
  </div>
  <div class="tag-controls">
    <label class="tag-group" for="divisionTags">
      Divisions
      <select id="divisionTags" multiple size="8" aria-label="Select one or more division tags">
__DIVISION_TAGS__
      </select>
    </label>
    <label class="tag-group" for="otherTags">
      Other tags
      <select id="otherTags" multiple size="8" aria-label="Select one or more other tags">
__DLC_TAGS__
      </select>
    </label>
  </div>
  <div class="selected-tags-controls">
    <div id="selectedTags" class="selected-tags" aria-live="polite">
      <strong>Selected tags:</strong><span id="selectedTagList">None</span>
    </div>
    <button id="clearTags" type="button">Clear all selected tags</button>
  </div>
</div>
<p id="count"></p>
<main>
__CARDS__
</main>
<script>
const q = document.getElementById('q');
const type = document.getElementById('type');
const divisionTags = document.getElementById('divisionTags');
const otherTags = document.getElementById('otherTags');
const tagSearch = document.getElementById('tagSearch');
const selectedTagList = document.getElementById('selectedTagList');
const clearTags = document.getElementById('clearTags');
const cards = [...document.querySelectorAll('.card')];
const tagLists = [divisionTags, otherTags];

function filter() {
  let visibleCount = 0;
  const selectedDivisions = [...divisionTags.selectedOptions].map(option => option.value);
  const selectedOtherTags = [...otherTags.selectedOptions].map(option => option.value);
  selectedTagList.replaceChildren();
  const selectedTags = [...selectedDivisions, ...selectedOtherTags];
  if (selectedTags.length) {
    for (const tag of selectedTags) {
      const chip = document.createElement('span');
      chip.className = 'selected-tag';
      const label = document.createElement('span');
      label.textContent = tag;
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Remove ' + tag);
      remove.addEventListener('click', () => {
        for (const list of tagLists) {
          for (const option of list.options) {
            if (option.value === tag) option.selected = false;
          }
        }
        filter();
      });
      chip.append(label, remove);
      selectedTagList.append(chip);
    }
  } else {
    selectedTagList.textContent = 'None';
  }
  for (const card of cards) {
    const articleDivisions = card.dataset.divisions ? card.dataset.divisions.split('|') : [];
    const articleOtherTags = card.dataset.dlcs ? card.dataset.dlcs.split('|') : [];
    const matches = (!q.value || card.dataset.search.includes(q.value.toLowerCase()))
      && (!type.value || card.dataset.type === type.value)
      && (!selectedDivisions.length || selectedDivisions.some(tag => articleDivisions.includes(tag)))
      && (!selectedOtherTags.length || selectedOtherTags.some(tag => articleOtherTags.includes(tag)));
    card.classList.toggle('hidden', !matches);
    if (matches) visibleCount++;
  }
  document.getElementById('count').textContent = visibleCount + ' articles';
}

tagSearch.addEventListener('input', () => {
  const search = tagSearch.value.toLowerCase();
  for (const list of tagLists) {
    for (const option of list.options) {
      option.hidden = !option.text.toLowerCase().includes(search);
    }
  }
});

[q, type, ...tagLists].forEach(control => control.addEventListener('input', filter));
clearTags.addEventListener('click', () => {
  for (const list of tagLists) {
    for (const option of list.options) option.selected = false;
  }
  filter();
});
filter();
</script></html>"""


def render(posts: list[dict]) -> str:
    division_tags = sorted({tag for post in posts for tag in post["divisions"]}, key=str.casefold)
    dlc_tags = sorted({tag for post in posts for tag in post["dlc"]}, key=str.casefold)

    def options(values):
        return "\n".join(
            f'        <option value="{html.escape(value, quote=True)}">{html.escape(value)}</option>'
            for value in values
        )

    cards = []
    for post in posts:
        tags = post["tags"]
        visible_text = steam_summary_html(post["contents"], 500)
        card = (
            f'<article class="card" data-type="{html.escape(post["type"], quote=True)}" '
            f'data-divisions="{html.escape("|".join(post["divisions"]), quote=True)}" '
            f'data-dlcs="{html.escape("|".join(post["dlc"]), quote=True)}" '
            f'data-tags="{html.escape("|".join(tags), quote=True)}" '
            f'data-search="{html.escape((post["title"] + " " + " ".join(tags)).casefold(), quote=True)}">'
            f'<h2><a href="{html.escape(post["url"], quote=True)}" target="_blank" rel="noopener">'
            f'{html.escape(post["title"])}</a></h2><div class="muted">{post["date"]}</div><div class="tags">'
            + "".join(f'<span class="tag">{html.escape(tag)}</span>' for tag in tags)
            + f'</div><div class="summary">{visible_text}</div></article>'
        )
        cards.append(card)
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return (PAGE.replace("__GENERATED__", generated)
            .replace("__DIVISION_TAGS__", options(division_tags))
            .replace("__DLC_TAGS__", options(dlc_tags))
            .replace("__CARDS__", "\n".join(cards)))
