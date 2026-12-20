(function () {
  const nav = document.getElementById('nav'), main = document.getElementById('principale'), stato = document.getElementById('stato');
  const idee = MITL.idee.sort((a, b) => a.n - b.n); let pulisci = null, attuale = null;
  nav.innerHTML = idee.map(i => `<a href="#${i.n}" data-n="${i.n}"><b>${i.n}</b><span><em>${MITL.esc(i.verbo)}</em>${MITL.esc(i.titolo)}</span></a>`).join('');
  function mostra(db, sposta) {
    const i = idee.find(x => '#' + x.n === location.hash) || idee[0]; if (!i || i === attuale) return;
    if (pulisci) { try { pulisci(); } catch (e) { console.error(e); } } pulisci = null; attuale = i;
    nav.querySelectorAll('a').forEach(a => a.dataset.n == i.n ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    const el = document.createElement('section'); el.className = 'idea idea-' + i.n; main.replaceChildren(el); main.scrollTop = 0; window.scrollTo(0, 0);
    document.title = i.titolo + ' · Chi paga i droni?';
    try { pulisci = i.monta(el, db); } catch (e) { console.error(e); el.innerHTML = '<p class="attesa">Questa idea non si è caricata.</p>'; }
    if (sposta) main.focus({ preventScroll: true });
  }
  MITL.dati().then(db => {
    stato.innerHTML = `<i class="${db.live ? 'vivo' : 'copia'}"></i>${db.live ? 'Dati live' : 'Copia salvata dei dati (sito non raggiungibile)'}<span class="sep"> · </span><br>Database aggiornato il ${db.aggiornato.split('-').reverse().join('/')}`;
    mostra(db); addEventListener('hashchange', () => mostra(db, true));
  }).catch(e => { console.error(e); stato.textContent = 'Dati non disponibili'; main.innerHTML = '<p class="attesa">Non riesco a caricare i dati. Controlla la connessione e ricarica la pagina.</p>'; });
})();
