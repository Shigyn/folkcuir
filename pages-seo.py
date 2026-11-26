# Folkcuir : genere les pages SEO a partir de index.html (en-tete, pied et sections reutilises),
# plus sitemap.xml, robots.txt et 404.html.
# Usage : python -I pages-seo.py   (relancer apres toute modification de index.html)
import io, json, os, re

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://shigyn.github.io/folkcuir/'
DOSSIER = '/folkcuir/'          # chemin du site sur GitHub Pages (pour la page 404)
APERCU = True                   # False a la mise en ligne : robots.txt ouvert

# Ancres de l'accueil qui deviennent des pages dediees
MENU = {'#mesure': 'sur-mesure/', '#cuir': 'cuir-folklore/', '#bois': 'gravure-bois/', '#folklore': 'cuir-folklore/#folklore'}
# Ancres qui restent sur l'accueil (depuis une sous-page : ../#ancre)
ANCRES_ACCUEIL = ('#creations', '#contact')
ETIQUETTE = 'etiquette'
CTA = ('<a class="bouton bouton-laiton" href="https://wa.me/32465265628?text=Bonjour%20Folkcuir%2C%20je%20voudrais%20un%20devis%20pour%20" '
       'target="_blank" rel="noopener">Demander un devis sur WhatsApp</a>')
BOUTON_404 = 'bouton bouton-laiton'

FAQ_MESURE = [
    ('Combien coûte une pièce sur mesure ?', 'Le prix dépend de la pièce, du cuir ou du bois choisi et des finitions. Envoyez votre idée sur WhatsApp : le devis est gratuit et sans engagement.'),
    ('Quel est le délai de fabrication ?', 'Comptez de quelques jours à quelques semaines selon la pièce. Le délai est indiqué dans le devis. Pour Noël ou une marche, pensez à commander tôt.'),
    ('Pouvez-vous reproduire une pièce ancienne ?', 'Oui : envoyez des photos de la pièce et ses mesures. Folkcuir la refait à l’identique ou en l’adaptant à votre taille.'),
    ('Où récupérer ma commande ?', 'Les pièces se récupèrent à l’atelier, à Charleroi, au moment convenu ensemble.'),
]
FAQ_CUIR = [
    ('Faites-vous des ceinturons pour les marches folkloriques ?', 'Oui : ceinturons de tambour, baudriers et cuirs d’uniforme, fabriqués à vos mesures et dans le respect de la tenue de votre compagnie.'),
    ('Peut-on équiper toute une compagnie ?', 'Oui, sur devis groupé. Indiquez le nombre de pièces et les tailles, Folkcuir vous fait une proposition.'),
    ('Pouvez-vous marquer mes initiales dans le cuir ?', 'Oui : initiales, prénom ou logo peuvent être frappés ou gravés dans le cuir.'),
]
FAQ_BOIS = [
    ('Que peut-on graver sur le bois ?', 'Un prénom, une date, un texte, un logo ou même une photo. Le laser grave avec une grande finesse.'),
    ('Faites-vous des cadeaux personnalisés ?', 'Oui : plaques, planches, décorations de Noël, souvenirs de naissance ou de mariage, à votre nom.'),
    ('Travaillez-vous pour les entreprises et les clubs ?', 'Oui : enseignes, plaques et objets gravés au logo de votre société, club ou compagnie.'),
]

PAGES = [
    dict(chemin='cuir-folklore/', titre='Maroquinerie artisanale et cuir de folklore à Charleroi | Folkcuir',
         description='Ceinturons de tambour, baudriers, sacoches et ceintures en cuir faits main sur mesure à Charleroi. Équipements de marche folklorique, devis gratuit sur WhatsApp.',
         sur='Atelier cuir', h1='Maroquinerie artisanale et cuir de folklore',
         intro='Ceinturons de tambour, baudriers, sacoches d’équitation et ceintures : chaque pièce est coupée, cousue et finie à la main dans l’atelier de Charleroi, à vos mesures.',
         blocs=[('article', 'cuir', 'ateliers'), ('section', 'folklore', None), ('section', 'creations', None)], faq=FAQ_CUIR, fil='Cuir et folklore'),
    dict(chemin='gravure-bois/', titre='Gravure et découpe laser sur bois à Charleroi | Folkcuir',
         description='Gravure laser artisanale sur bois à Charleroi : plaques, enseignes, cadeaux personnalisés, décorations découpées. Prénom, date, photo ou logo. Devis gratuit.',
         sur='L’Atelier du Bois Gravé', h1='Gravure et découpe laser sur bois',
         intro='Un prénom, une date, une photo ou un logo gravé au trait près : L’Atelier du Bois Gravé Folkcuir personnalise le bois pour vos cadeaux, vos enseignes et vos décorations.',
         blocs=[('article', 'bois', 'ateliers'), ('section', 'creations', None)], faq=FAQ_BOIS, fil='Gravure sur bois'),
    dict(chemin='sur-mesure/', titre='Création sur mesure en cuir et en bois, devis gratuit | Folkcuir Charleroi',
         description='Votre pièce en cuir ou en bois faite sur mesure à Charleroi : à vos mesures, à votre nom, à vos couleurs. Envoyez votre idée, devis gratuit et sans engagement.',
         sur='Sur mesure', h1='Création sur mesure en cuir et en bois',
         intro='Pas de catalogue figé : chaque pièce part de votre idée. Une photo, un croquis, une pièce ancienne à refaire ou quelques mots suffisent pour commencer.',
         blocs=[('section', 'mesure', None), ('section', 'sur-mesure', None), ('section', 'contact', None)], faq=FAQ_MESURE, fil='Sur mesure'),
]

NL = '\n'

# ------------------------------------------------------------------ outils
def element(html, tag, ident):
    m = re.search(r'<%s\b[^>]*\bid="%s"[^>]*>' % (tag, re.escape(ident)), html)
    if not m:
        raise SystemExit('introuvable : %s#%s' % (tag, ident))
    pos, prof = m.end(), 1
    motif = re.compile(r'<(/?)%s\b' % tag)
    while prof:
        n = motif.search(html, pos)
        prof += -1 if n.group(1) else 1
        pos = n.end()
    return html[m.start():html.index('>', pos) + 1]

def pages_cibles():
    return set(v.split('#')[0] for v in MENU.values())

def reecrire_liens(bloc, prefixe):
    """Ancres devenues pages -> prefixe + page ; pages deja relatives -> prefixe + page ; ancres de l'accueil -> prefixe + ancre."""
    for ancre, page in MENU.items():
        bloc = bloc.replace('href="%s"' % ancre, 'href="%s%s"' % (prefixe, page))
    if prefixe:
        for page in pages_cibles():
            bloc = re.sub(r'href="(?!\.\./|https?:)%s' % re.escape(page), 'href="%s%s' % (prefixe, page), bloc)
        for ancre in ANCRES_ACCUEIL:
            bloc = bloc.replace('href="%s"' % ancre, 'href="%s%s"' % (prefixe, ancre))
        bloc = bloc.replace('href="#haut"', 'href="%s"' % prefixe)
    return bloc

def faq_html(faq):
    items = (NL + '      ').join('<details class="revele"><summary>%s</summary><p>%s</p></details>' % (q, a) for q, a in faq)
    return ('  <section class="faq">' + NL + '    <h2 class="faq-titre revele">Questions fréquentes</h2>' + NL
            + '    <div class="faq-liste">' + NL + '      ' + items + NL + '    </div>' + NL + '  </section>')

def jsonld(o):
    return '<script type="application/ld+json">%s</script>' % json.dumps(o, ensure_ascii=False)

def ecrire(chemin, texte):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    io.open(chemin, 'w', encoding='utf-8', newline='').write(texte)

# ------------------------------------------------------------------ accueil
src = io.open(os.path.join(ICI, 'index.html'), encoding='utf-8').read()
tete = src[src.index('<header class="tete"'):src.index('</header>') + 9]
accueil = src.replace(tete, reecrire_liens(tete, ''))
if 'rel="canonical"' not in accueil:
    accueil = accueil.replace('<meta name="description"', '<link rel="canonical" href="%s">' % SITE + NL + '<meta name="description"', 1)
ecrire(os.path.join(ICI, 'index.html'), accueil)
src = accueil

head = src[:src.index('</head>')]
head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', head, flags=re.S)
head = re.sub(r'<link rel="canonical" href="[^"]*">\n?', '', head)
corps_debut = src[src.index('<body>'):src.index('<main id="haut">')]
corps_fin = src[src.index('</main>'):]

def entete_page(titre, description, canonical, prefixe_css):
    h = head
    h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % titre, h)
    h = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % description, h)
    h = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % titre, h)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="%s">' % description, h)
    if canonical:
        h = h.replace('<meta name="description"', '<link rel="canonical" href="%s">' % canonical + NL + '<meta name="description"', 1)
    return re.sub(r'href="style\.css', 'href="%sstyle.css' % prefixe_css, h)

# ------------------------------------------------------------------ sous-pages
for p in PAGES:
    r = '../'
    h = entete_page(p['titre'], p['description'], SITE + p['chemin'], r)
    ld = [
        {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': p['fil'], 'item': SITE + p['chemin']}]},
        {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in p['faq']]},
    ]
    h += NL.join(jsonld(o) for o in ld) + NL

    debut = reecrire_liens(corps_debut, r)
    actuelle = 'href="%s%s"' % (r, p['chemin'])
    debut = debut.replace(actuelle, actuelle + ' aria-current="page"', 1)

    blocs = []
    for tag, ident, enveloppe in p['blocs']:
        b = element(src, tag, ident)
        b = ('  <section class="%s">' % enveloppe + NL + '    ' + b + NL + '  </section>') if enveloppe else '  ' + b
        blocs.append(reecrire_liens(b, r))

    entete = ('  <nav class="ariane" aria-label="Fil d’Ariane"><a href="%s">Accueil</a><span aria-current="page">%s</span></nav>' % (r, p['fil']) + NL
              + '  <header class="page-entete">' + NL
              + '    <p class="%s">%s</p>' % (ETIQUETTE, p['sur']) + NL
              + '    <h1>%s</h1>' % p['h1'] + NL
              + '    <p>%s</p>' % p['intro'] + NL
              + '    ' + CTA + NL + '  </header>')
    fin = corps_fin.replace('src="app.js', 'src="%sapp.js' % r)
    html = (h + '</head>' + NL + debut + '<main id="haut">' + NL + entete + NL + NL
            + (NL + NL).join(blocs) + NL + NL + faq_html(p['faq']) + NL + fin)
    ecrire(os.path.join(ICI, p['chemin'], 'index.html'), html)

# ------------------------------------------------------------------ sitemap, robots, 404
urls = [SITE] + [SITE + p['chemin'] for p in PAGES]
ecrire(os.path.join(ICI, 'sitemap.xml'),
       '<?xml version="1.0" encoding="UTF-8"?>' + NL + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + NL
       + NL.join('  <url><loc>%s</loc></url>' % u for u in urls) + NL + '</urlset>' + NL)

robots = ('# Apercu : site cache aux moteurs. A la mise en ligne, mettre APERCU = False dans pages-seo.py.' + NL
          + 'User-agent: *' + NL + 'Disallow: /' + NL) if APERCU else ('User-agent: *' + NL + 'Allow: /' + NL)
ecrire(os.path.join(ICI, 'robots.txt'), robots + NL + 'Sitemap: %ssitemap.xml' % SITE + NL)

h404 = entete_page('Page introuvable | ' + re.search(r'<title>(.*?)</title>', head).group(1).split(' : ')[0],
                   'Cette page n’existe pas ou a changé d’adresse.', None, DOSSIER)
if '<meta name="robots"' not in h404:
    h404 = h404.replace('<title>', '<meta name="robots" content="noindex">' + NL + '<title>', 1)
debut404 = reecrire_liens(corps_debut, DOSSIER)
html404 = (h404 + '</head>' + NL + debut404 + '<main id="haut">' + NL
           + '  <header class="page-entete page-404">' + NL
           + '    <p class="%s">Erreur 404</p>' % ETIQUETTE + NL
           + '    <h1>Cette page n’existe pas</h1>' + NL
           + '    <p>Le lien est peut-être ancien, ou la page a changé d’adresse.</p>' + NL
           + '    <a class="%s" href="%s">Revenir à l’accueil</a>' % (BOUTON_404, DOSSIER) + NL
           + '  </header>' + NL + corps_fin.replace('src="app.js', 'src="%sapp.js' % DOSSIER))
ecrire(os.path.join(ICI, '404.html'), html404)
print('%d pages + accueil, sitemap.xml, robots.txt, 404.html' % len(PAGES))
