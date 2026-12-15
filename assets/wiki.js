const find = document.querySelector('#find')
const results = document.querySelector('#results')
const html = document.documentElement
html.dataset.theme = localStorage.getItem('wiki-theme') || 'light'
document.querySelector('#theme').onclick = () => {
  html.dataset.theme = html.dataset.theme === 'dark' ? 'light' : 'dark'
  localStorage.setItem('wiki-theme',html.dataset.theme)
}
let index
const normalize = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'')
async function search() {
  index ||= fetch('/search.json').then(response => response.json())
  const pages = await index
  results.replaceChildren()
  const term = normalize(find.value.trim())
  results.hidden = !term
  if (!term) return
  const hits = pages.filter(([key,section,title,text]) =>
    normalize([title,section,text].join(' ')).includes(term))
  hits.sort((a,b) => Number(normalize(b[2]).includes(term))-Number(normalize(a[2]).includes(term)))
  for (const [path,section,title] of hits.slice(0,30)) {
    const item = document.createElement('a')
    item.href = '/'+path
    item.textContent = section+'  /  '+title
    results.append(item)
  }
  if (!hits.length) {
    const empty = document.createElement('p')
    empty.textContent = html.lang==='es'?'Sin resultados':'No results'
    results.append(empty)
  }
}
find.oninput = search
find.onfocus = search
document.addEventListener('keydown', event => {
  if (event.key==='/' && event.target!==find) { event.preventDefault(); find.focus() }
  if (event.key==='Escape') { results.hidden=true; find.blur() }
  if (event.key==='Enter' && event.target===find) results.querySelector('a')?.click()
})
document.addEventListener('click', event => {
  if (!event.target.closest('.search')) results.hidden=true
})
const lane = document.querySelector('#lane')
if (lane) lane.onchange = () => {
  for (const section of document.querySelectorAll('.board section')) {
    let count = 0
    for (const card of section.querySelectorAll('[data-lane]')) {
      card.hidden = Boolean(lane.value && lane.value!==card.dataset.lane)
      if (!card.hidden) count++
    }
    section.querySelector('b').textContent=count
  }
}
