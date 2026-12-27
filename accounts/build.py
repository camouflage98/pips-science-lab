#!/usr/bin/env python3
"""Make the site with family accounts, from the live site's index.html and the files in this folder.

  python3 accounts/build.py                              the prototype: made-up families, nothing leaves the browser
  python3 accounts/build.py https://X.supabase.co KEY    the real thing. KEY is the public ("publishable" or "anon") key

It writes accounts/out/, which is what a host such as Cloudflare Pages serves. The live site is not touched.
"""
import json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def build(out, url='', key=''):
    if re.search(r'service_role|sb_secret', key): sys.exit('That is the secret key. Use the public key, and replace the secret one now.')
    page = (ROOT / 'index.html').read_text(encoding='utf-8')

    def swap(old, new):
        nonlocal page
        assert page.count(old) == 1, f'index.html changed. Update build.py: {old[:70]}'
        page = page.replace(old, new)
    swap("resume();if(!preview&&(P.list.length>1||(!P.list.length&&!P.asked)))hello();\n",
         f"const BACKEND={json.dumps({'url': url.rstrip('/'), 'key': key})};\n" + ('const DEMO=null;\n' if url else (HERE / 'demo.js').read_text(encoding='utf-8')) + (HERE / 'accounts.js').read_text(encoding='utf-8'))
    swap('const count=(', 'let count=(')
    swap("Nicknames and progress are saved in this browser only, on this device. They are never sent to us. Clearing the browser's data removes them.",
         "Without an account, nicknames and progress are saved in this browser only and are never sent to us. With a family account, we store the parent's email, each child's nickname and Pip color, and their progress. A parent can see or erase all of it at any time.")
    swap('See which chapters each player finished on this device, and rename or remove players.', 'See which chapters each child finished, rename or remove players, or use a free family account to play on every device.')
    swap('\n<style>\nfooter{', '\n' + (HERE / 'accounts.html').read_text(encoding='utf-8') + '\n<style>\nfooter{')
    out = Path(out); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    if url:
        # the script moves to its own file, so the browser can be told to run nothing else and to talk to nobody else
        i, j = page.rindex('<script>'), page.rindex('</script>')
        (out / 'app.js').write_text(page[i + 8:j], encoding='utf-8')
        page = page[:i] + '<script src="app.js">' + page[j:]
        rule = f"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self' {url}; base-uri 'none'; form-action 'none'"
        page = page.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{rule}">', 1)
        (out / '_headers').write_text(f"/*\n  Content-Security-Policy: {rule}; frame-ancestors 'none'\n  Strict-Transport-Security: max-age=31536000\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n")
    (out / 'index.html').write_text(page, encoding='utf-8')
    for d in ('voice', 'fonts'): shutil.copytree(ROOT / d, out / d)
    for f in ('icon.svg', 'apple-touch-icon.png'): shutil.copy(ROOT / f, out / f)


if __name__ == '__main__':
    if len(sys.argv) not in (1, 3): sys.exit(__doc__)
    build(HERE / 'out', *sys.argv[1:]); print('Made', HERE / 'out')
