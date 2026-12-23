#!/usr/bin/env python3
"""Builds the Arabic pages (ar/index.html, ar/mh-resize.html) from the English ones.

The English pages already hold every Arabic text (in <span class="a">); this script gives the
Arabic version its own address for search engines: Arabic <html lang>, title, description,
canonical, Open Graph and FAQ structured data, and links that work one folder down.
Run from the site root:  python3 tools/build_ar.py
GitHub runs it after every push (.github/workflows/build-ar.yml), so never edit ar/ by hand.
"""
import json, os, re, sys

SITE = 'https://solutionbymh.com'
PAGES = {
    'index.html': dict(
        en='/', ar='/ar/',
        title='MH Solution · إضافات وأدوات Illustrator للمصممين',
        desc='MH Solution بتعمل إضافات وأدوات مجانية للمصممين. ابدأ بـ MH Resize: حوّل تصميم واحد في Adobe Illustrator لكل مقاسات حملتك، من بوستات السوشيال لحد الفلكس.',
        og='MH Solution: أدوات بتشيل عنك الشغل الممل في التصميم',
        next=('https://solutionbymh.com/?', 'https://solutionbymh.com/ar/?')),
    'mh-resize.html': dict(
        en='/mh-resize.html', ar='/ar/mh-resize.html',
        title='MH Resize · إضافة مجانية لـ Illustrator تحوّل تصميمك لأكتر من ١٠٠ مقاس',
        desc='أداة مجانية لتغيير المقاسات في Adobe Illustrator: حوّل تصميم واحد لأكتر من ١٠٠ مقاس: سوشيال، إعلانات جوجل، مطبوعات نقاط البيع والفلكس. لوجو مناسب لكل شكل، هوامش أمان، ونص عربي متقسّم صح. للماك والويندوز.',
        og='MH Resize لـ Adobe Illustrator: تصميم واحد، وكل المقاسات',
        next=('https://solutionbymh.com/mh-resize.html?', 'https://solutionbymh.com/ar/mh-resize.html?')),
}

EN_INIT_RE = re.compile(r"const ALT='/ar/'\+location\.pathname[^\n]*\n.*?\n\$\('lang'\)\.addEventListener\('click',\(\)=>\{try\{localStorage\.setItem\('mh-lang','ar'\)\}catch\(e\)\{\}location\.href=ALT\+location\.hash\}\);", re.S)
AR_INIT = ("const ALT=location.pathname.replace(/^\\/ar\\//,'/');\n"
           "set('ar');\n"
           "$('lang').addEventListener('click',()=>{try{localStorage.setItem('mh-lang','en')}catch(e){}location.href=ALT+location.hash});")

def strip(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h)).strip()

def faq_ar(s):
    out = []
    for q, a in re.findall(r'<summary>.*?<span class="a">(.*?)</span></summary>\s*<p>.*?<span class="a">(.*?)</span></p>', s, re.S):
        out.append({"@type": "Question", "name": strip(q), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}})
    return out

def drop_english(html):
    """Remove every <span class="e">…</span> (nested spans included) outside scripts and styles:
    on the Arabic page the language button goes to the English page, so the English text is not needed."""
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>)', html, flags=re.S)
    for i in range(0, len(parts), 2):
        t, out, pos = parts[i], [], 0
        while True:
            a = t.find('<span class="e">', pos)
            if a < 0:
                out.append(t[pos:]); break
            out.append(t[pos:a]); depth, j = 0, a
            for m in re.finditer(r'<span\b[^>]*>|</span>', t[a:]):
                depth += 1 if m.group(0) != '</span>' else -1
                if depth == 0:
                    j = a + m.end(); break
            else:
                j = len(t)
            pos = j
        parts[i] = ''.join(out)
    return ''.join(parts)

def build(src, name):
    m = PAGES[name]
    s = src
    s = s.replace('<html lang="en" dir="ltr">', '<html lang="ar" dir="rtl">', 1)
    s = re.sub(r'<title>[^<]*</title>', '<title>' + m['title'] + '</title>', s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="' + m['desc'] + '">', s, count=1)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="' + m['og'] + '">', s, count=1)
    s = re.sub(r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="' + m['desc'] + '">', s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="' + SITE + m['ar'] + '">', s, count=1)
    s = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="' + SITE + m['ar'] + '">', s, count=1)
    s = s.replace('<meta property="og:locale" content="en_US">', '<meta property="og:locale" content="ar_EG">', 1)
    s = s.replace('<meta property="og:locale:alternate" content="ar_EG">', '<meta property="og:locale:alternate" content="en_US">', 1)
    # FAQ structured data in Arabic, read from the page itself
    def ld(mo):
        data = json.loads(mo.group(1))
        for node in data.get('@graph', []):
            if node.get('@type') == 'FAQPage':
                node['inLanguage'] = 'ar'; node['url'] = SITE + m['ar']; node['mainEntity'] = faq_ar(src) or node['mainEntity']
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '</script>'
    s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', ld, s, count=1, flags=re.S)
    # links: assets and media from the site root, other pages from the root, these two pages stay in /ar/
    s = re.sub(r'\b(src|href|poster)="((?:assets|media)/[^"]*)"', r'\1="/\2"', s)
    s = re.sub(r'\b(href)="((?:privacy|terms|stats)\.html[^"]*)"', r'\1="/\2"', s)
    # forms come back to the Arabic page
    s = s.replace('value="' + m['next'][0], 'value="' + m['next'][1])
    # language: always Arabic here; the button goes to the English page
    s, n = EN_INIT_RE.subn(lambda _: AR_INIT, s, count=1)
    if not n:
        sys.exit(name + ': language start-up code not found; update tools/build_ar.py')
    return drop_english(s)

def main(root='.'):
    os.makedirs(os.path.join(root, 'ar'), exist_ok=True)
    for name in PAGES:
        src = open(os.path.join(root, name), encoding='utf-8').read()
        out = build(src, name)
        open(os.path.join(root, 'ar', name), 'w', encoding='utf-8').write(out)
        print('ar/' + name, 'written')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
