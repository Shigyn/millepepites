# La Boutique aux mille pepites : genere les pages SEO a partir de index.html (en-tete, pied et sections reutilises),
# plus sitemap.xml, robots.txt et 404.html.
# Usage : python -I pages-seo.py   (relancer apres toute modification de index.html)
import io, json, os, re

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://shigyn.github.io/millepepites/'
DOSSIER = '/millepepites/'      # chemin du site sur GitHub Pages (pour la page 404)
APERCU = True                   # False a la mise en ligne : robots.txt ouvert

# Ancres de l'accueil qui deviennent des pages dediees
MENU = {'#univers': 'univers/', '#idees-cadeaux': 'idees-cadeaux/', '#comment': 'comment-commander/'}
# Ancres qui restent sur l'accueil (depuis une sous-page : ../#ancre)
ANCRES_ACCUEIL = ('#moi', '#suivre')
ETIQUETTE = 'sur-titre'
CTA = '<a class="bouton bouton-or" href="https://www.instagram.com/la_boutique_aux_mille_pepites" target="_blank" rel="noopener">Suivre mes pépites sur Instagram</a>'
BOUTON_404 = 'bouton bouton-plein'

FAQ_UNIVERS = [
    ('Quelles boutiques retrouve-t-on sur La Boutique aux mille pépites ?', 'Six boutiques en ligne : Farmasi pour la beauté et les parfums, Pretty Univers pour les bougies, Chez Pascal pour l’épicerie fine, L’univers de Sabrina pour les bonbons et la maison, Hachille & Co pour les animaux, et Lagados pour toute la famille.'),
    ('Est-ce plus cher de passer par vos liens ?', 'Non. Vous payez exactement le même prix que sur la boutique. La boutique me reverse une petite commission, sans rien changer pour vous.'),
    ('Qui livre la commande ?', 'La boutique choisie : elle encaisse le paiement, prépare la commande et vous la livre, avec son propre suivi.'),
]
FAQ_IDEES = [
    ('Quelle idée cadeau de Noël pour une femme ?', 'Un coffret beauté ou un parfum Farmasi, accompagné d’une bougie parfumée Pretty Univers : un cadeau qui plaît presque à coup sûr.'),
    ('Quel cadeau pour un gourmand ?', 'Un assortiment d’épicerie fine Chez Pascal pour l’apéro des fêtes, ou un grand bocal de bonbons en vrac de L’univers de Sabrina.'),
    ('Peut-on faire un cadeau à son chien ou son chat ?', 'Oui : Hachille & Co propose des jouets et des accessoires pour faire plaisir aux animaux de la maison, et Lagados a aussi un rayon animaux.'),
]
FAQ_COMMANDE = [
    ('Comment commander ?', 'Choisissez un univers, cliquez sur « Découvrir », puis commandez directement sur la boutique, comme sur n’importe quel site marchand.'),
    ('Le paiement est-il sécurisé ?', 'Oui : il est géré directement par la boutique où vous commandez. Vos coordonnées bancaires ne passent jamais par ce site.'),
    ('Peut-on vous demander conseil avant d’acheter ?', 'Bien sûr. Écrivez-moi sur Instagram, TikTok ou Facebook : je vous aide à trouver le bon cadeau selon la personne et votre budget.'),
]

PAGES = [
    dict(chemin='univers/', titre='Farmasi, bougies Pretty Univers, épicerie fine, bonbons, animaux | La Boutique aux mille pépites',
         description='Six boutiques en ligne réunies : beauté Farmasi, bougies Pretty Univers, épicerie fine Chez Pascal, bonbons L’univers de Sabrina, Hachille & Co pour les animaux et Lagados.',
         sur='Les 6 univers', h1='Six boutiques réunies pour toutes vos envies',
         intro='Beauté, bougies, épicerie fine, bonbons, animaux, famille : chaque univers est une vraie boutique en ligne, au même prix.',
         blocs=[('section', 'univers', None)], faq=FAQ_UNIVERS, fil='Les 6 univers'),
    dict(chemin='idees-cadeaux/', titre='Idées cadeaux de Noël pour elle, les gourmands, les enfants et les animaux | La Boutique aux mille pépites',
         description='Idées cadeaux de Noël : coffret beauté, bougie parfumée, panier d’épicerie fine, bonbons, jouets et cadeaux pour animaux. Trouvez le bon cadeau selon la personne.',
         sur='Idées cadeaux', h1='Idées cadeaux de Noël, selon la personne',
         intro='Pour elle, pour les gourmands, pour les enfants, pour la maison ou pour les animaux : voici où chercher.',
         blocs=[('section', 'idees-cadeaux', None), ('section', 'univers', None)], faq=FAQ_IDEES, fil='Idées cadeaux'),
    dict(chemin='comment-commander/', titre='Comment commander, au même prix | La Boutique aux mille pépites',
         description='Vous choisissez un univers, vous commandez directement sur la boutique avec un paiement sécurisé, et vous êtes livré chez vous. Même prix, conseils gratuits.',
         sur='Comment commander', h1='Comment commander, simplement',
         intro='Vous choisissez, vous commandez sur la boutique, vous êtes livré. Et le prix ne change pas.',
         blocs=[('section', 'comment', None), ('section', 'univers', None)], faq=FAQ_COMMANDE, fil='Comment commander'),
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
    blocs = [b.replace('src="photos/', 'src="%sphotos/' % r) for b in blocs]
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
