/* Folkcuir — apercu LocWeb : menu, revelations, filtres des creations, demande de devis vers WhatsApp. */
(function () {
  document.documentElement.classList.add('js');
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var WA = '32465265628';

  // En-tete : filet au defilement ; menu mobile place sous l'en-tete.
  var tete = $('[data-tete]'), burger = $('[data-burger]'), menu = $('[data-menu]');
  function hauteur() { document.documentElement.style.setProperty('--haut-tete', tete.getBoundingClientRect().bottom + 'px'); }
  addEventListener('scroll', function () { tete.classList.toggle('colle', scrollY > 10); hauteur(); }, { passive: true });
  addEventListener('resize', hauteur); hauteur();
  burger.addEventListener('click', function () { hauteur(); var o = menu.classList.toggle('ouvert'); burger.setAttribute('aria-expanded', o); });
  $$('a', menu).forEach(function (a) { a.addEventListener('click', function () { menu.classList.remove('ouvert'); burger.setAttribute('aria-expanded', 'false'); }); });

  // Diaporama du hero : une photo toutes les 5,5 s, points cliquables, pause si l'onglet est cache.
  var diapos = $$('[data-diapos] .diapo'), points = $('[data-points]'), legende = $('[data-legende-texte]');
  if (diapos.length > 1) {
    var n = 0, minuteur;
    points.innerHTML = diapos.map(function (d, i) { return '<button type="button" aria-label="Photo ' + (i + 1) + ' : ' + d.getAttribute('data-legende') + '"' + (i === 0 ? ' aria-current="true"' : '') + '></button>'; }).join('');
    var boutons = $$('button', points);
    var aller = function (i) {
      diapos[n].classList.remove('active'); boutons[n].removeAttribute('aria-current');
      n = (i + diapos.length) % diapos.length;
      var d = diapos[n]; d.loading = 'eager';
      d.classList.add('active'); boutons[n].setAttribute('aria-current', 'true');
      legende.textContent = d.getAttribute('data-legende');
      diapos[(n + 1) % diapos.length].loading = 'eager';
    };
    var lancer = function () { clearInterval(minuteur); if (!matchMedia('(prefers-reduced-motion: reduce)').matches) minuteur = setInterval(function () { if (!document.hidden) aller(n + 1); }, 5500); };
    boutons.forEach(function (b, i) { b.addEventListener('click', function () { aller(i); lancer(); }); });
    diapos[1].loading = 'eager';
    lancer();
  }

  // Revelations au defilement.
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('vu'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    $$('.revele').forEach(function (el, i) { el.style.transitionDelay = (i % 4) * 70 + 'ms'; io.observe(el); });
  } else $$('.revele').forEach(function (el) { el.classList.add('vu'); });

  // Filtres des creations.
  $$('[data-filtre]').forEach(function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-filtre');
      $$('[data-filtre]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      $$('[data-grille] .piece').forEach(function (p) { p.classList.toggle('cache', f !== 'tout' && p.getAttribute('data-type') !== f); });
    });
  });

  // Demande de devis : compose le message et l'ouvre dans WhatsApp.
  var form = $('[data-formulaire]'), note = $('[data-note]');
  if (form) form.addEventListener('submit', function (e) {
    e.preventDefault();
    var prenom = form.prenom.value.trim(), idee = form.idee.value.trim(), type = form.type.value;
    $$('.champ', form).forEach(function (c) { c.classList.remove('erreur'); });
    if (!prenom || !idee) {
      if (!prenom) form.prenom.closest('.champ').classList.add('erreur');
      if (!idee) form.idee.closest('.champ').classList.add('erreur');
      note.textContent = 'Indiquez votre prénom et décrivez la pièce voulue.';
      note.classList.add('alerte');
      return;
    }
    note.classList.remove('alerte');
    note.textContent = 'WhatsApp s’ouvre avec votre message : ajoutez vos photos et envoyez.';
    var msg = 'Bonjour Folkcuir, je suis ' + prenom + '. Je voudrais un devis pour ' + type + ' : ' + idee;
    window.open('https://wa.me/' + WA + '?text=' + encodeURIComponent(msg), '_blank', 'noopener');
  });
})();
