const find = document.querySelector('#find')
const results = document.querySelector('#results')
const html = document.documentElement
try { html.dataset.theme = localStorage.getItem('wiki-theme') || 'light' }
catch { html.dataset.theme = 'light' }
document.querySelector('#theme').onclick = () => {
  html.dataset.theme = html.dataset.theme === 'dark' ? 'light' : 'dark'
  try { localStorage.setItem('wiki-theme',html.dataset.theme) } catch {}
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

// Review is a clipboard handoff. A check mark is never a workflow transition.
const es = html.lang==='es'
const t = (en,spanish) => es ? spanish : en
const catalog = JSON.parse(document.body.dataset.review)
const legacyKey = 'wiki:views:v1:' + document.body.dataset.wiki
const storageKey = 'wiki:views:v2:' + document.body.dataset.wiki
const delivery = n => catalog[n][2] || 0
const toggles = [...document.querySelectorAll('.view-toggle')]
const all = document.querySelector('.view-all')
const scope = () => toggles.filter(input => !input.closest('[data-lane][hidden]'))
let persistent = true
function storedMarks() {
  const data = JSON.parse(localStorage.getItem(storageKey) ?? localStorage.getItem(legacyKey) ?? 'null')
  // An old list of card numbers applies only to unversioned submissions.
  if (Array.isArray(data)) {
    const marks = Object.fromEntries(data.map(n=>[n,[0,true]]))
    for (const n of Object.keys(catalog)) marks[n] ??= [0,false]
    return marks
  }
  return data && typeof data==='object' ? data : {}
}
function loadViews() {
  let marks = {}
  try { marks = storedMarks() } catch { persistent=false }
  return new Set(Object.keys(catalog).filter(n=>
    marks[n]?.[0]===delivery(n) ? marks[n][1]===true : catalog[n][1]
  ))
}
let views = loadViews()
const bar = document.createElement('section')
bar.className='view-bar'
bar.setAttribute('aria-label', t('Viewed cards','Tarjetas vistas'))
const count = document.createElement('strong')
const feedback = document.createElement('span')
feedback.role='status'
const copy = document.createElement('button')
const clear = document.createElement('button')
const list = document.createElement('button')
copy.textContent=t('Copy','Copiar')
clear.textContent=t('Clear marks','Quitar marcas')
list.textContent=t('See list','Ver lista')
bar.append(count,copy,list,clear,feedback)
document.body.append(bar)

function drawViews() {
  for (const input of toggles) {
    input.checked = views.has(input.dataset.number)
    input.closest('.ticket')?.classList.toggle('marked',input.checked)
  }
  if (all) {
    const items = scope()
    all.hidden = !items.length
    all.textContent = items.every(i=>i.checked) ? t('Unmark all','Desmarcar todas') : t('Mark all','Marcar todas')
  }
  count.textContent = views.size + (views.size===1?t(' marked',' marcada'):t(' marked',' marcadas'))
  bar.hidden = !views.size
  document.body.classList.toggle('has-views',Boolean(views.size))
  feedback.textContent = persistent ? '' : t('This page only','Solo en esta página')
}
function saveViews() {
  try {
    const marks = storedMarks()
    for (const n of Object.keys(catalog)) {
      // A stale tab must not overwrite checks for a newer submission.
      if (marks[n]?.[0] > delivery(n)) continue
      marks[n] = [delivery(n),views.has(n)]
    }
    localStorage.setItem(storageKey,JSON.stringify(marks))
  }
  catch { persistent=false }
  drawViews()
}
function toggle(input,on) {
  if(on) views.add(input.dataset.number)
  else views.delete(input.dataset.number)
}
for (const input of toggles) input.onchange=()=>{toggle(input,input.checked);saveViews()}
if(all) all.onclick=()=>{
  const items = scope()
  const on = !items.every(i=>i.checked)
  for(const item of items) toggle(item,on)
  saveViews()
}
if(lane) lane.addEventListener('change',drawViews)
clear.onclick=()=>{views.clear();saveViews()}
function reviewList() {
  const rows = [...views].sort((a,b)=>Number(a)-Number(b))
    .map(n=>n+' '+catalog[n][0].replace(/[\r\n]+/g,' '))
  return [t('Viewed:','Vistas:'), ...rows].join('\n')
}
function showList() {
  const dialog = document.createElement('dialog')
  dialog.className='view-modal'
  const title = document.createElement('h2')
  title.textContent=t('Copy into chat','Copia la lista al chat')
  const box = document.createElement('textarea')
  box.readOnly=true
  box.rows=12
  box.value=reviewList()
  box.ariaLabel=title.textContent
  const exit=document.createElement('button')
  exit.textContent=t('Close','Cerrar')
  exit.onclick=()=>dialog.close()
  dialog.onclose=()=>dialog.remove()
  dialog.append(title,box,exit)
  document.body.append(dialog)
  dialog.showModal()
  box.select()
}
list.onclick=showList
copy.onclick=async()=>{
  const text=reviewList()
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    const area = document.createElement('textarea')
    area.value=text
    area.readOnly=true
    area.className='copy-source'
    document.body.append(area)
    area.select()
    let copied=false
    try { copied=document.execCommand('copy') } catch {}
    area.remove()
    if(!copied) return showList()
  }
  feedback.textContent=t('Copied. Paste into chat.','Copiado. Pégalo en el chat.')
}
window.addEventListener('storage',e=>{
  if(e.key===storageKey){views=loadViews();drawViews()}
})
window.addEventListener('pageshow',e=>{
  if(e.persisted){views=loadViews();drawViews()}
})
drawViews()

// Open journal tabs should reflect reviews acknowledged in the chat.
if (location.pathname.startsWith('/journal/') || location.pathname==='/' || location.pathname==='/index.html') {
  let checking = false
  async function checkReviews() {
    if (checking || document.hidden || document.querySelector('dialog[open]') ||
        [...document.querySelectorAll('audio,video')].some(a=>!a.paused) ||
        document.activeElement===find || find.value || lane?.value || window.getSelection()?.toString()) return
    checking=true
    try {
      const response=await fetch('/journal/revision.txt',{cache:'no-store'})
      if (!response.ok) return
      const next=await response.text()
      if (next!==document.body.dataset.revision) location.reload()
    } catch { /* The local server can be restarting. */ }
    finally { checking=false }
  }
  document.addEventListener('visibilitychange',checkReviews)
  window.addEventListener('focus',checkReviews)
  setInterval(checkReviews,15000)
}

// Preserve native links for opening an original in a new tab.
document.addEventListener('click', event => {
  const shot=event.target.closest('.frame')
  if (!shot?.closest('.frames') || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button!==0) return
  event.preventDefault()
  const photos=[...shot.closest('.frames').querySelectorAll('.frame')]
  let idx=photos.indexOf(shot)
  const viewer=document.createElement('dialog')
  viewer.className='lightbox'
  viewer.setAttribute('aria-label',t('Screenshots','Capturas'))
  const img=new Image()
  const controls=document.createElement('footer')
  const original=document.createElement('a')
  original.target='_blank'
  original.rel='noopener'
  const step = delta => {
    idx=(idx+photos.length+delta)%photos.length
    const a=photos[idx]
    img.alt=a.title || a.querySelector('img')?.alt || t('Screenshot','Captura')
    original.href=img.src=a.href
    original.textContent=(idx+1)+' / '+photos.length+'   '+(a.dataset.label || img.alt)+'  ↗'
  }
  controls.append(original)
  const button=(label,icon,action)=>{
    const b=document.createElement('button')
    b.textContent=icon
    b.ariaLabel=b.title=label
    b.onclick=action
    controls.append(b)
  }
  if(photos.length>1){
    button(t('Previous','Anterior'),'←',()=>step(-1))
    button(t('Next','Siguiente'),'→',()=>step(1))
  }
  button(t('Close','Cerrar'),'✕',()=>viewer.close())
  viewer.onkeydown=e=>{
    if(e.key==='ArrowRight') step(1)
    if(e.key==='ArrowLeft') step(-1)
  }
  viewer.onclick=e=>{if(e.target===viewer) viewer.close()}
  viewer.onclose=()=>viewer.remove()
  viewer.append(img,controls)
  document.body.append(viewer)
  step(0)
  viewer.showModal()
})

const quick = document.querySelector('.quick-toggle')
if (quick) {
  const viewKey = 'wiki:quick:' + document.body.dataset.wiki
  const setQuick = value => {
    quick.setAttribute('aria-pressed',String(value))
    quick.closest('article').classList.toggle('quick',value)
    quick.textContent=value?t('Show notes','Ver notas'):t('Quick view','Vista rápida')
  }
  try { setQuick(localStorage.getItem(viewKey)==='1') } catch { setQuick(false) }
  quick.onclick = () => {
    const value=quick.getAttribute('aria-pressed')!=='true'
    setQuick(value)
    try { localStorage.setItem(viewKey,value?'1':'0') } catch {}
  }
}
