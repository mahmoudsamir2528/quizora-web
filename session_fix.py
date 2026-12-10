"""Stop the app from silently becoming a guest and overwriting a player's data.

The bug: _restoreSession() deleted the stored session whenever the token
refresh failed for ANY reason, then _ensureSignedIn() signed in a brand-new
anonymous user. A network blip at app start therefore turned a signed-in
player into a guest, with no prompt, and the guest's economy row (0 coins,
level 1) then replaced the numbers on the device.

The fix, in four places:
  1. storage remembers that this device has held a real account, and whether
     that account's session was lost;
  2. a refused refresh token is treated as a real expiry, a timeout or 5xx is
     not: the session is kept and retried later;
  3. a device that has held a real account never signs in anonymously again:
     it reports the lost session instead;
  4. the economy path stands down while the session is lost, so the local
     numbers stay on the device untouched until the player signs back in, and
     the home screen asks for the sign-in in plain words.

Run from the repo root:  python3 design-src/session_fix.py [src]
"""

import io
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'src'

# The fix is merged into the app's main now, so a build from main already has
# it. This script stays for the older branches and the design preview: when the
# source is already fixed there is nothing to do and the build must not fail.
_already = ROOT + '/lib/core/storage/local_store.dart'
try:
    if 'had_account' in io.open(_already, encoding='utf-8').read():
        print('session fix already in the source; nothing to do')
        sys.exit(0)
except FileNotFoundError:
    sys.exit('local_store.dart not found under %r' % ROOT)


def patch(path, old, new, count=1):
    full = ROOT + '/' + path
    s = io.open(full, encoding='utf-8').read()
    n = s.count(old)
    if n != count:
        sys.exit('anchor found %d times (expected %d) in %s: %r'
                 % (n, count, full, old[:70]))
    s = s.replace(old, new, count)
    io.open(full, 'w', encoding='utf-8').write(s)
    print('patched', full)


# 1. Storage: remember the account, and whether its session was lost. --------
patch(
    'lib/core/storage/local_store.dart',
    """  Future<void> saveAuthSession(Map<String, dynamic> session) => _settings.put('auth_session', session);
  Future<void> clearAuthSession() => _settings.delete('auth_session');
""",
    """  Future<void> saveAuthSession(Map<String, dynamic> session) {
    // A session that belongs to a real account is remembered as such for good:
    // if it is ever lost, the app asks for a sign-in instead of quietly
    // starting a guest identity over the player's own progress.
    if ((session['provider'] as String? ?? 'guest') != 'guest') {
      _settings.put('had_account', true);
      _settings.put('account_lost', false);
    }
    return _settings.put('auth_session', session);
  }

  Future<void> clearAuthSession() => _settings.delete('auth_session');

  /// True once this device has held a real account (Google or email). It is
  /// only cleared by an explicit sign-out or account deletion.
  bool get hadAccount => _settings.get('had_account', defaultValue: false) as bool;

  /// True when a real account's session could not be restored. The app must
  /// ask the player to sign in again rather than play on as a guest.
  bool get accountLost => _settings.get('account_lost', defaultValue: false) as bool;

  Future<void> markAccountLost() async {
    await _settings.put('had_account', true);
    await _settings.put('account_lost', true);
  }

  Future<void> clearAccountFlags() async {
    await _settings.put('had_account', false);
    await _settings.put('account_lost', false);
  }
""",
)

# 2. Backend: the lost-session state, and what a failed refresh means. -------
patch(
    'lib/core/backend/supabase_api.dart',
    """  Map<String, String> get _headers => {""",
    """  /// True when a real account's session could not be restored: the app must
  /// ask the player to sign in again instead of playing on as a guest.
  bool sessionLost = false;

  Map<String, String> get _headers => {""",
)

patch(
    'lib/core/backend/supabase_api.dart',
    """    if (name != null) _accountName = name;
    _store?.saveAuthSession({""",
    """    if (name != null) _accountName = name;
    sessionLost = false;
    _store?.saveAuthSession({""",
)

patch(
    'lib/core/backend/supabase_api.dart',
    """  Future<void> _ensureSignedIn() async {
    if (signedIn) return;
    if (await _restoreSession()) return;
    await signInAnonymously();
  }
""",
    """  Future<void> _ensureSignedIn() async {
    if (signedIn) return;
    if (await _restoreSession()) return;
    // A device that has ever held a real account never becomes a guest again.
    // Starting a fresh anonymous identity here is what quietly put a guest's
    // level 1 and 10 coins over a signed-in player's progress.
    final store = _store;
    if (sessionLost || (store != null && (store.accountLost || store.hadAccount))) {
      sessionLost = true;
      if (store != null) await store.markAccountLost();
      throw const SessionLostException();
    }
    await signInAnonymously();
  }
""",
)

patch(
    'lib/core/backend/supabase_api.dart',
    """    } catch (_) {
      _clearAuth();
      await store.clearAuthSession();
      return false;
    }
  }
""",
    """    } catch (e) {
      // A refused refresh token is a real expiry. A timeout, an offline moment
      // or a 5xx is not, and deleting the stored session for one of those is
      // exactly how a signed-in player silently became a new guest.
      final status = e is DioException ? (e.response?.statusCode ?? 0) : 0;
      final rejected = status == 400 || status == 401 || status == 403;
      if (rejected) {
        await store.markAccountLost();
        _clearAuth();
        await store.clearAuthSession();
        return false;
      }
      return true; // keep the session and its tokens; try the refresh again
    }
  }
""",
)

patch(
    'lib/core/backend/supabase_api.dart',
    """  Future<void> signOut() async {
    _clearAuth();
    await _store?.clearAuthSession();
  }
""",
    """  Future<void> signOut() async {
    _clearAuth();
    sessionLost = false;
    await _store?.clearAuthSession();
    // Signing out is the player's own choice: the next sign-in may be a guest.
    await _store?.clearAccountFlags();
  }
""",
)

# The exception the callers already swallow (they fall back to local play).
s = io.open(ROOT + '/lib/core/backend/supabase_api.dart', encoding='utf-8').read()
if 'class SessionLostException' not in s:
    marker = '/// Minimal Supabase REST client (Auth + PostgREST) over Dio.'
    if marker not in s:
        sys.exit('no SupabaseApi doc block in supabase_api.dart')
    s = s.replace(
        marker,
        """/// The stored session of a real account is gone: the player must sign in
/// again. Callers treat it like any other backend failure and keep the local
/// numbers, so nothing is written as a guest.
class SessionLostException implements Exception {
  const SessionLostException();
  @override
  String toString() => 'SessionLostException';
}

""" + marker,
        1,
    )
    io.open(ROOT + '/lib/core/backend/supabase_api.dart', 'w', encoding='utf-8').write(s)
    print('added SessionLostException')

# 3. Providers: no server economy on a lost session; sign in fresh, not link.
patch(
    'lib/app/providers.dart',
    """  bool get _serverEconomy {
    final api = _api;
    return api != null && api.config.isConfigured;
  }
""",
    """  bool get _serverEconomy {
    final api = _api;
    if (api == null || !api.config.isConfigured) return false;
    // A lost session is not a reason to run the guest path: the player's own
    // numbers stay on the device, untouched, until they sign in again.
    return !api.sessionLost;
  }
""",
)

patch(
    'lib/app/providers.dart',
    """    final api = _api;
    if (api == null || !api.config.isConfigured) return null;
    await api.ensureSignedIn();""",
    """    final api = _api;
    if (api == null || !api.config.isConfigured) return null;
    // No economy work at all on a lost session: no bootstrap, no awards, no
    // adoption of server totals. The device keeps its own numbers until the
    // player signs back in.
    if (api.sessionLost) return null;
    await api.ensureSignedIn();""",
)

patch(
    'lib/app/providers.dart',
    """    if (googleSignInUsesRedirect) {
      try {
        state = AuthState(busy: true);
        await api.ensureSignedIn();
        final url = await api.googleLinkUrl(currentPageUrl());
        navigateTo(url);
""",
    """    if (googleSignInUsesRedirect) {
      try {
        state = AuthState(busy: true);
        // A lost session signs in fresh instead of linking: linking would
        // attach Google to a brand-new guest identity rather than to the
        // player's own account.
        final url = api.sessionLost
            ? api.googleSignInUrl(currentPageUrl())
            : await _googleLinkUrl(api);
        navigateTo(url);
""",
)

patch(
    'lib/app/providers.dart',
    """      await api.ensureSignedIn(); // guest session exists so the link keeps its id
""",
    """      // The guest session is what the link keeps its id from; with a lost
      // session there is nothing to link and the sign-in is a plain one.
      if (!api.sessionLost) {
        await api.ensureSignedIn();
      }
""",
)

patch(
    'lib/app/providers.dart',
    """  Future<void> signOut() async {
    await ref.read(supabaseApiProvider)?.signOut();
    state = const AuthState();
  }
""",
    """  /// Step one of the web sign-in: make sure there is a guest session to link
  /// the Google identity onto, then ask for the linking URL.
  Future<String> _googleLinkUrl(SupabaseApi api) async {
    await api.ensureSignedIn();
    return api.googleLinkUrl(currentPageUrl());
  }

  Future<void> signOut() async {
    await ref.read(supabaseApiProvider)?.signOut();
    state = const AuthState();
  }
""",
)

# 4. Home: say it plainly, and offer the sign-in. ---------------------------
patch(
    'lib/features/home/home_screen.dart',
    """          children: [
            Stack(""",
    """          children: [
            if (ref.read(localStoreProvider).accountLost ||
                (ref.read(supabaseApiProvider)?.sessionLost ?? false))
              const _SessionLostNotice(),
            Stack(""",
)

home = io.open(ROOT + '/lib/features/home/home_screen.dart', encoding='utf-8').read()
if 'class _SessionLostNotice' not in home:
    home = home.rstrip() + """

/// The account's session could not be restored. Say so in plain words and
/// offer the sign-in, instead of leaving the player on a guest profile that
/// would write over their own coins and level.
class _SessionLostNotice extends ConsumerWidget {
  const _SessionLostNotice();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final arabic = Localizations.localeOf(context).languageCode == 'ar';
    final text = arabic
        ? 'الحساب مش مسجّل دخول دلوقتى. تقدّمك على الجهاز محفوظ زى ما هو — سجّل دخول تانى علشان يترجع لصاحبك.'
        : 'Your account is signed out. Your progress on this device is untouched, sign in again to bring it back.';
    final action = arabic ? 'تسجيل الدخول' : 'Sign in';
    return Container(
      margin: const EdgeInsets.fromLTRB(AppDimens.page, AppDimens.s12, AppDimens.page, 0),
      padding: const EdgeInsets.all(AppDimens.s12),
      decoration: BoxDecoration(
        color: theme.colorScheme.errorContainer,
        borderRadius: BorderRadius.circular(AppDimens.s12),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              text,
              style: theme.textTheme.bodySmall?.copyWith(color: theme.colorScheme.onErrorContainer),
            ),
          ),
          const SizedBox(width: AppDimens.s8),
          TextButton(
            onPressed: () {
              ref.read(authProvider.notifier).signInWithGoogle();
            },
            child: Text(action),
          ),
        ],
      ),
    );
  }
}
"""
    io.open(ROOT + '/lib/features/home/home_screen.dart', 'w', encoding='utf-8').write(home)
    print('added _SessionLostNotice')

print('session fix applied')
