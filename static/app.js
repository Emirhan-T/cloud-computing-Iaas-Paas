const $ = (selector) => document.querySelector(selector);
const money = (cents) => new Intl.NumberFormat('tr-TR', {style: 'currency', currency: 'GBP'}).format(cents / 100);
const number = (value) => new Intl.NumberFormat('tr-TR').format(value);
const esc = (value) => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const names = {
  '85123A':'Kalp detaylı beyaz mumluk', '84029G':'Örgü desenli sıcak su torbası',
  '84029E':'Kalpli kırmızı sıcak su torbası', '22752':'Matruşka kutu seti · 7 parça',
  '22633':'Bayrak desenli el ısıtıcısı', '22632':'Kırmızı puantiyeli el ısıtıcısı',
  '84879':'Renkli kuş dekoru', '22086':'Retro yılbaşı kağıt zinciri',
  '22114':'Çay temalı sıcak su torbası', '21212':'Puantiyeli kek kalıbı · 72 adet',
  '22961':'Desenli reçel hazırlama seti', '22469':'Hasır kalp · küçük',
  '22470':'Hasır kalp · büyük', '85099B':'Puantiyeli büyük alışveriş çantası',
  '22910':'Vintage yılbaşı kağıt zinciri', '22197':'Mini patlamış mısır kutusu',
  '22866':'Terrier desenli el ısıtıcısı', '22865':'Baykuş desenli el ısıtıcısı',
  '22867':'Kuş desenli el ısıtıcısı', '22112':'Çikolata temalı sıcak su torbası',
  '21479':'Kuru kafa desenli sıcak su torbası', '22111':'Terrier desenli sıcak su torbası',
  '22837':'Matruşka desenli sıcak su torbası', '22423':'Üç katlı pasta standı'
};
const title = (product) => names[product.id] || product.name;
let products = [], simulation = {running: false}, category = 'Tümü', query = '', cart = {};
let cartRequestId = null, checkingOut = false, productsSignature = '', toastTimer;
try {
  const saved = JSON.parse(localStorage.getItem('bulut-cart') || '{}');
  if (saved && typeof saved === 'object' && !Array.isArray(saved)) {
    cart = Object.fromEntries(Object.entries(saved).filter(([id, qty]) => /^[0-9A-Za-z]+$/.test(id) && Number.isInteger(qty) && qty > 0 && qty <= 999));
  }
  cartRequestId = localStorage.getItem('bulut-request-id');
} catch (_) { cart = {}; }

function newRequestId() {
  return globalThis.crypto?.randomUUID?.() || `order-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}
function persistCart(renew = true) {
  if (renew || !cartRequestId) cartRequestId = newRequestId();
  try { localStorage.setItem('bulut-cart', JSON.stringify(cart)); localStorage.setItem('bulut-request-id', cartRequestId); } catch (_) {}
  $('#cart-count').textContent = Object.values(cart).reduce((sum, qty) => sum + qty, 0);
}
function toast(message) {
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 3500);
}
async function api(path, body) {
  const response = await fetch(path, body === undefined ? {cache: 'no-store'} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'İşlem tamamlanamadı. Tekrar deneyin.');
  return result;
}

// Ürün fotoğrafı yerine yerel, basit temsili çizimler; dış servis bağımlılığı yok.
function illustration(product, index) {
  const colors = ['#a36e5d','#7c9784','#b38a59','#9296a7','#a88088','#6b9299'];
  const color = colors[index % colors.length];
  const n = product.name;
  let art;
  if (n.includes('BAG')) {
    art = `<path d="M47 65h106l-7 100H54Z" fill="${color}"/><path d="M74 72V50a26 26 0 0 1 52 0v22" stroke="${color}" stroke-width="8" fill="none"/><g fill="#f4e9db">${[75,100,125].map(x => [90,115,140].map(y => `<circle cx="${x}" cy="${y}" r="4"/>`).join('')).join('')}</g>`;
  } else if (n.includes('HEART') && !n.includes('BOTTLE') && !n.includes('HOTTIE')) {
    art = `<path d="M100 153C15 105 38 48 73 61q20 3 27 22 10-22 31-22c41 0 54 49-31 92Z" fill="none" stroke="${color}" stroke-width="13"/><path d="M100 62V26" stroke="#b0a58d" stroke-width="3"/><circle cx="100" cy="24" r="5" fill="none" stroke="#b0a58d" stroke-width="3"/>`;
    if (n.includes('HOLDER')) art += '<path d="M79 112h42v32H79Z" fill="#f6ede0"/><ellipse cx="100" cy="112" rx="21" ry="5" fill="#d5c7af"/><path d="M100 109q-10-12 0-22 10 11 0 22Z" fill="#dca85a"/>';
  } else if (n.includes('CAKESTAND')) {
    art = `<path d="M100 33v124" stroke="${color}" stroke-width="6"/><ellipse cx="100" cy="64" rx="35" ry="8" fill="#f6f4ee" stroke="${color}" stroke-width="3"/><ellipse cx="100" cy="102" rx="52" ry="10" fill="#f6f4ee" stroke="${color}" stroke-width="3"/><ellipse cx="100" cy="143" rx="69" ry="12" fill="#f6f4ee" stroke="${color}" stroke-width="3"/><path d="M83 170h34l-8-13H91Z" fill="${color}"/><circle cx="100" cy="27" r="7" fill="none" stroke="${color}" stroke-width="3"/>`;
  } else if (n.includes('BIRD ORNAMENT')) {
    art = `<path d="M57 111q-8-45 30-48 32-5 39 30l37 12-35 9q-14 35-49 17l-31 17 9-37Z" fill="${color}"/><path d="M75 94q22-15 40 12-14 19-37 8Z" fill="#ffffff45"/><circle cx="112" cy="81" r="3" fill="#253d35"/><path d="m127 88 14 5-14 5" fill="#c7a165"/><path d="M89 132v24m18-24v24M80 158h18m0 0h18" stroke="#8f7c5d" stroke-width="3"/>`;
  } else if (n.includes('CHAIN')) {
    art = `<g fill="none" stroke-width="10" transform="rotate(-24 100 100)"><ellipse cx="46" cy="100" rx="19" ry="32" stroke="${color}"/><ellipse cx="82" cy="100" rx="19" ry="32" stroke="#c5b28e"/><ellipse cx="118" cy="100" rx="19" ry="32" stroke="${color}"/><ellipse cx="154" cy="100" rx="19" ry="32" stroke="#c5b28e"/></g>`;
  } else if (n.includes('CAKE CASES') || n.includes('POPCORN') || n.includes('BOXES') || n.includes('JAM')) {
    art = `<path d="M53 77h94l-12 83H65Z" fill="${color}"/><ellipse cx="100" cy="77" rx="47" ry="12" fill="#f2eadc" stroke="${color}" stroke-width="3"/><path d="m70 88 7 62m19-62v62m24-62-6 62m21-62-8 62" stroke="#ffffff40" stroke-width="5"/><path d="M59 169h82" stroke="#ac9c84" stroke-width="3"/>`;
  } else {
    art = `<path d="M83 34h34v27q25 8 25 33v55q0 19-19 19H77q-19 0-19-19V94q0-25 25-33Z" fill="${color}"/><path d="M86 23h28v15H86Z" fill="#bfae97"/><path d="M95 30h10" stroke="#ede4d6" stroke-width="3"/><path d="M100 132q-35-21-23-36 13-11 23 5 11-16 23-5 13 15-23 36Z" fill="#f1e6dc"/><path d="M70 149h60" stroke="#ffffff30" stroke-width="3"/>`;
  }
  return `<svg viewBox="0 0 200 200" role="img" aria-label="${esc(title(product))} — temsili çizim">${art}</svg>`;
}

function renderProducts() {
  const filtered = products.filter(p => (category === 'Tümü' || p.category === category) &&
    `${title(p)} ${p.name} ${p.id}`.toLocaleLowerCase('tr').includes(query.toLocaleLowerCase('tr')));
  $('#product-count').textContent = `${filtered.length} ürün`;
  const tiles = ['#f0eae2','#e8eee7','#eee9e9','#e9ecee','#edece3','#ece6e1'];
  $('#products').innerHTML = filtered.length ? filtered.map(p => {
    const i = products.indexOf(p);
    return `<article class="product-card"><div class="product-image" style="--tile:${tiles[i % tiles.length]}"><span class="stock-badge">${p.stock > 0 ? `${number(p.stock)} adet stokta` : 'Stok tükendi'}</span>${illustration(p, i)}</div><div class="product-info"><p class="product-category">${esc(p.category)}</p><h3 title="${esc(p.name)}">${esc(title(p))}</h3><span class="product-code">Ürün kodu: ${esc(p.id)}</span><div class="product-bottom"><span class="product-price">${money(p.price_cents)}</span><button class="add-button" data-add="${esc(p.id)}" ${p.stock <= 0 ? 'disabled' : ''} aria-label="${esc(title(p))} sepete ekle">+ Sepete ekle</button></div></div></article>`;
  }).join('') : '<p class="empty">Aradığın ürün bulunamadı. Başka bir kelime deneyebilirsin.</p>';
}

function renderCart() {
  const entries = Object.entries(cart).map(([id, qty]) => ({product: products.find(p => p.id === id), qty})).filter(item => item.product);
  $('#cart-items').innerHTML = entries.length ? entries.map(({product: p, qty}) => `<div class="cart-row"><div><h3>${esc(title(p))}</h3><small>${money(p.price_cents)} / adet</small><div class="quantity"><button data-quantity="${esc(p.id)}" data-delta="-1" aria-label="${esc(title(p))} adedini azalt" ${checkingOut ? 'disabled' : ''}>−</button><span>${qty}</span><button data-quantity="${esc(p.id)}" data-delta="1" aria-label="${esc(title(p))} adedini artır" ${checkingOut ? 'disabled' : ''}>+</button></div><button class="remove-item" data-remove="${esc(p.id)}" ${checkingOut ? 'disabled' : ''}>Sepetten çıkar</button></div><div class="cart-row-price">${money(qty * p.price_cents)}</div></div>`).join('') : '<p class="empty">Sepetin henüz boş.<br>Koleksiyondan bir şeyler keşfet.</p>';
  $('#cart-total').textContent = money(entries.reduce((sum, {product, qty}) => sum + qty * product.price_cents, 0));
  $('#checkout').disabled = entries.length === 0 || checkingOut;
  $('#checkout').textContent = checkingOut ? 'Sipariş oluşturuluyor…' : 'Demo siparişi oluştur';
}

function renderDashboard(state) {
  simulation = state.simulation;
  $('#metric-revenue').textContent = money(state.metrics.revenue_cents);
  for (const key of ['orders', 'units', 'stock']) $(`#metric-${key}`).textContent = number(state.metrics[key]);
  $('#sim-dot').classList.toggle('running', simulation.running);
  $('#sim-status').textContent = simulation.error ? 'Akış durdu' : simulation.running ? 'Çalışıyor' : simulation.position === simulation.total ? 'Tamamlandı' : simulation.position ? 'Duraklatıldı' : 'Hazır';
  $('#sim-position').textContent = `${simulation.position} / ${simulation.total} örnek sipariş`;
  $('#sim-progress').style.width = `${simulation.total ? simulation.position / simulation.total * 100 : 0}%`;
  $('#toggle-simulation').textContent = simulation.running ? 'Akışı duraklat' : simulation.position ? 'Akışa devam et' : 'Akışı başlat';
  $('#toggle-simulation').disabled = simulation.position === simulation.total;
  $('#orders').innerHTML = state.orders.length ? state.orders.map(o => `<tr><td>#${o.id}<br><small class="secondary" style="font-size:11px">${esc(o.source === 'simulation' ? `Fatura ${o.source_key.slice(6)}` : 'Mağaza siparişi')}</small></td><td><span class="source-tag ${o.source === 'web' ? 'web' : ''}">${o.source === 'web' ? 'Mağaza' : 'Excel · HTTP'}</span></td><td>${new Date(o.created_at).toLocaleTimeString('tr-TR', {hour:'2-digit', minute:'2-digit', second:'2-digit'})}</td><td>${money(o.total_cents)}</td></tr>`).join('') : '<tr><td colspan="4" class="empty">Henüz sipariş yok. Akışı başlat veya mağazadan sipariş ver.</td></tr>';
  $('#top-products').innerHTML = state.top_products.length ? state.top_products.map((p, i) => `<div class="rank-item"><span class="rank-num">${i + 1}</span><div class="rank-info"><span class="rank-name" title="${esc(p.name)}">${esc(title(products.find(product => product.name === p.name) || {name: p.name}))}</span><div class="rank-bar"><span style="width:${Math.max(3, p.quantity / state.top_products[0].quantity * 100)}%"></span></div></div><span class="rank-qty">${number(p.quantity)} adet</span></div>`).join('') : '<p class="empty">İlk satışla birlikte burada görünecek.</p>';
  $('#error-banner').hidden = !simulation.error;
  if (simulation.error) $('#error-banner').textContent = simulation.error;
}

async function refresh() {
  const state = await api('/api/state');
  products = state.products;
  const signature = JSON.stringify(products);
  if (signature !== productsSignature) { renderProducts(); productsSignature = signature; }
  renderDashboard(state);
  $('#connection-status').textContent = 'Güncel';
}
async function poll() {
  try { await refresh(); }
  catch (_) {
    $('#connection-status').textContent = 'Bağlantı kesildi';
    $('#error-banner').textContent = 'Sunucuya bağlanılamadı. Yeniden deneniyor…';
    $('#error-banner').hidden = false;
  }
  setTimeout(poll, 2000);
}

function showView(view) {
  $('#shop-view').hidden = view !== 'shop';
  $('#dashboard-view').hidden = view !== 'dashboard';
  document.querySelectorAll('[data-view]').forEach(button => {
    const active = button.dataset.view === view;
    button.classList.toggle('active', active);
    button.setAttribute('aria-selected', String(active));
  });
  history.replaceState(null, '', view === 'dashboard' ? '#panel' : location.pathname);
}
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => showView(button.dataset.view)));
$('#categories').addEventListener('click', event => {
  const button = event.target.closest('[data-category]');
  if (!button) return;
  category = button.dataset.category;
  document.querySelectorAll('[data-category]').forEach(b => b.classList.toggle('active', b === button));
  renderProducts();
});
$('#search').addEventListener('input', event => { query = event.target.value; renderProducts(); });
$('#products').addEventListener('click', event => {
  const button = event.target.closest('[data-add]');
  if (!button || checkingOut) return;
  const product = products.find(p => p.id === button.dataset.add);
  if ((cart[product.id] || 0) >= Math.min(product.stock, 999)) return toast('Bu ürün için stok sınırına ulaştın.');
  cart[product.id] = (cart[product.id] || 0) + 1;
  persistCart(); renderCart(); toast('Ürün sepetine eklendi.');
});
$('#open-cart').addEventListener('click', () => { renderCart(); $('#cart-dialog').showModal(); });
$('#close-cart').addEventListener('click', () => $('#cart-dialog').close());
$('#cart-dialog').addEventListener('click', event => { if (event.target === $('#cart-dialog')) $('#cart-dialog').close(); });
$('#cart-items').addEventListener('click', event => {
  if (checkingOut) return;
  const remove = event.target.closest('[data-remove]');
  const step = event.target.closest('[data-quantity]');
  if (remove) delete cart[remove.dataset.remove];
  else if (step) {
    const id = step.dataset.quantity;
    const next = cart[id] + Number(step.dataset.delta);
    if (next > Math.min(products.find(p => p.id === id).stock, 999) && next > cart[id]) return toast('Yeterli stok yok.');
    if (next <= 0) delete cart[id]; else cart[id] = next;
  } else return;
  persistCart(); renderCart();
});
$('#checkout').addEventListener('click', async () => {
  if (checkingOut || !Object.keys(cart).length) return;
  checkingOut = true; persistCart(false); renderCart();
  try {
    const result = await api('/api/orders', {request_id: cartRequestId, items: Object.entries(cart).map(([product_id, quantity]) => ({product_id, quantity}))});
    cart = {}; persistCart(); $('#cart-dialog').close();
    toast(`Sipariş #${result.id} oluşturuldu. Teşekkürler!`);
    await refresh();
  } catch (error) { toast(error.message); }
  finally { checkingOut = false; renderCart(); }
});
$('#toggle-simulation').addEventListener('click', async () => {
  $('#toggle-simulation').disabled = true;
  try { await api('/api/simulation', {action: simulation.running ? 'pause' : 'start'}); await refresh(); }
  catch (error) { toast(error.message); }
  finally { $('#toggle-simulation').disabled = simulation.position === simulation.total; }
});
$('#reset-simulation').addEventListener('click', async () => {
  if (!confirm('Tüm demo siparişleri silinecek, stoklar başlangıca dönecek. Devam edilsin mi?')) return;
  try {
    await api('/api/simulation', {action:'reset'});
    cart = {}; persistCart(); renderCart(); await refresh(); toast('Demo sıfırlandı.');
  } catch (error) { toast(error.message); }
});
persistCart(false);
showView(location.hash === '#panel' ? 'dashboard' : 'shop');
poll();
