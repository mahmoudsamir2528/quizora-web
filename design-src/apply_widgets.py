"""Puts the mashrabiya header and the page transitions into the real app.

Run from the repo root by the design-preview workflow. Each edit is idempotent
and asserts its own result, so a silent miss fails the build instead of
publishing a half-designed app.
"""
import io
import re
import sys


def read(path):
    return io.open(path, encoding='utf-8').read()


def write(path, text):
    io.open(path, 'w', encoding='utf-8').write(text)


def swap_header():
    path = 'src/lib/features/home/home_screen.dart'
    s = read(path)
    if 'mashrabiya_header.dart' not in s:
        old_import = "import '../../core/widgets/home_motif.dart';"
        if old_import not in s:
            sys.exit('home_screen: motif import not found')
        s = s.replace(old_import, "import '../../core/widgets/mashrabiya_header.dart';")
        if 'HomeMotif(' not in s:
            sys.exit('home_screen: HomeMotif widget not found')
        s = s.replace('HomeMotif(', 'MashrabiyaHeader(')
        write(path, s)
    s = read(path)
    if 'HomeMotif' in s or 'MashrabiyaHeader()' not in s:
        sys.exit('home_screen: swap incomplete')
    print('home header: mashrabiya')


def add_transitions():
    path = 'src/lib/core/theme/app_theme.dart'
    s = read(path)
    if 'mashrabiya_page.dart' not in s:
        anchor = "import 'app_dimens.dart';"
        if anchor not in s:
            sys.exit('app_theme: import anchor not found')
        s = s.replace(anchor, anchor + "\nimport '../widgets/mashrabiya_page.dart';")
        anchor2 = '      dividerColor: hairline,\n    );'
        if anchor2 not in s:
            sys.exit('app_theme: ThemeData tail not found')
        s = s.replace(
            anchor2,
            '      dividerColor: hairline,\n'
            '      pageTransitionsTheme:\n'
            '          const PageTransitionsTheme(builders: mashrabiyaPageTransitions),\n'
            '    );',
        )
        write(path, s)
    if 'mashrabiyaPageTransitions' not in read(path):
        sys.exit('app_theme: transitions not applied')
    print('transitions: mashrabiya')



def fix_greeting_name():
    path = 'src/lib/features/home/home_screen.dart'
    s = read(path)
    if 'GreetingName(' not in s:
        anchor = "import '../../core/widgets/mashrabiya_header.dart';"
        if anchor not in s:
            sys.exit('home_screen: header import not found')
        s = s.replace(anchor, anchor)
        old = re.compile(
            r'Text\(\s*name,\s*maxLines: 1,\s*overflow: TextOverflow\.ellipsis,\s*'
            r'style: theme\.textTheme\.headlineMedium,\s*\)',
            re.S,
        )
        s, n = old.subn('GreetingName(name: name, style: theme.textTheme.headlineMedium)', s)
        if n != 1:
            sys.exit('home_screen: greeting name block matched %d times' % n)
        write(path, s)
    if 'GreetingName(' not in read(path):
        sys.exit('home_screen: greeting name not applied')
    print('greeting name: middle truncation')



def unify_name_limit():
    """One name length everywhere: 20, the same as the profile field."""
    path = 'src/lib/features/rooms/presentation/rooms_entry_screen.dart'
    s = read(path)
    if 'maxLength: 16,' in s:
        s = s.replace('maxLength: 16,', 'maxLength: 20,', 1)
        write(path, s)
    if 'maxLength: 16,' in read(path):
        sys.exit('rooms entry: name field still capped at 16')
    print('name limit: 20 everywhere')


swap_header()
add_transitions()
fix_greeting_name()
unify_name_limit()
print('widgets applied')
