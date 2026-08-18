
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'data/repositories.dart';
import 'models/models.dart';
import 'network/api_client.dart';
import 'network/api_exception.dart';
import 'storage/token_store.dart';

// --------------------------------------------------------------------------
// infrastructure
// --------------------------------------------------------------------------

final tokenStoreProvider = Provider<TokenStore>((ref) => TokenStore());

// The client knows nothing about auth state. AuthController subscribes to it
// instead — the reverse wiring would make apiClient depend on authProvider,
// which depends on authRepositoryProvider, which depends on apiClient again.
final apiClientProvider =
    Provider<ApiClient>((ref) => ApiClient(tokens: ref.watch(tokenStoreProvider)));

final authRepositoryProvider =
    Provider<AuthRepository>((ref) => AuthRepository(ref.watch(apiClientProvider)));
final loadsRepositoryProvider =
    Provider<LoadsRepository>((ref) => LoadsRepository(ref.watch(apiClientProvider)));
final vehiclesRepositoryProvider =
    Provider<VehiclesRepository>((ref) => VehiclesRepository(ref.watch(apiClientProvider)));
final documentsRepositoryProvider =
    Provider<DocumentsRepository>((ref) => DocumentsRepository(ref.watch(apiClientProvider)));
final verificationRepositoryProvider =
    Provider<VerificationRepository>((ref) => VerificationRepository(ref.watch(apiClientProvider)));
final listingsRepositoryProvider =
    Provider<ListingsRepository>((ref) => ListingsRepository(ref.watch(apiClientProvider)));
final tripsRepositoryProvider =
    Provider<TripsRepository>((ref) => TripsRepository(ref.watch(apiClientProvider)));
final notificationsRepositoryProvider =
    Provider<NotificationsRepository>((ref) => NotificationsRepository(ref.watch(apiClientProvider)));
final analyticsRepositoryProvider =
    Provider<AnalyticsRepository>((ref) => AnalyticsRepository(ref.watch(apiClientProvider)));

// --------------------------------------------------------------------------
// language
// --------------------------------------------------------------------------

const supportedLocales = [Locale('uz'), Locale('ru'), Locale('en')];

/// The chosen language.
///
/// First launch is deterministic: **Uzbek**, always. It used to follow the
/// handset, which made the same build open in a different language on every
/// device — an emulator set to en_US showed English to an Uzbek user — and
/// made "what does a new user see" unanswerable. Onboarding's very first
/// step is the language picker, so nothing is lost by not guessing.
///
/// The choice is persisted, so a user who picked Russian is not reset on the
/// next launch.
class LocaleController extends StateNotifier<Locale> {
  LocaleController(this._store) : super(const Locale('uz')) {
    _restore();
  }

  final TokenStore _store;

  Future<void> _restore() async {
    final saved = await _store.readLocale();
    if (saved != null) state = Locale(saved);
  }

  Future<void> set(Locale locale) async {
    state = locale;
    await _store.saveLocale(locale.languageCode);
  }
}

final localeProvider = StateNotifierProvider<LocaleController, Locale>(
  (ref) => LocaleController(ref.watch(tokenStoreProvider)),
);

// --------------------------------------------------------------------------
// session
// --------------------------------------------------------------------------

/// How the app is being used right now.
enum SessionMode {
  /// Still deciding — a stored token is being checked.
  unknown,

  /// No account. Browsing is allowed; acting is not.
  guest,

  /// Signed in.
  authenticated,
}

class AuthState {
  const AuthState({required this.mode, this.user, this.onboarded = true});

  final SessionMode mode;
  final AppUser? user;

  /// Whether the language/role introduction has been completed.
  ///
  /// Defaults to true so no transient state ever flashes onboarding at a
  /// returning user; `restore()` sets the real value before routing begins.
  final bool onboarded;

  bool get isAuthenticated => mode == SessionMode.authenticated && user != null;
  bool get isGuest => mode == SessionMode.guest;

  /// Which dashboard to show. Guests get the shipper-style browse view, which
  /// is the one that makes sense without an account.
  String get role => user?.primaryRole ?? 'GUEST';
}

class AuthController extends StateNotifier<AuthState> {
  AuthController(this._repository, this._tokens, ApiClient client)
      : super(const AuthState(mode: SessionMode.unknown)) {
    // A refresh token that no longer works means the session is over. Claiming
    // the callback here, rather than having the client reach into this
    // provider, is what keeps the dependency pointing one way.
    client.onSessionExpired = forceSignOut;
    restore();
  }

  final AuthRepository _repository;
  final TokenStore _tokens;

  /// Decide, at launch, whether there is a usable session.
  ///
  /// A stored token is not proof of one: it may have been revoked, or the
  /// account deactivated. So it is exchanged for the live user, and a server
  /// that rejects it ends the session.
  ///
  /// A failure to *reach* the server is a different thing entirely, and used
  /// to be treated the same: opening the app in a tunnel discarded a perfectly
  /// good token and made the driver re-request an OTP to get back in. The
  /// tokens are now kept unless the server actually refused them, so the next
  /// launch with signal restores the session silently.
  Future<void> restore() async {
    final onboarded = await _tokens.hasOnboarded();
    final token = await _tokens.readAccessToken();
    if (token == null) {
      state = AuthState(mode: SessionMode.guest, onboarded: onboarded);
      return;
    }
    try {
      final user = await _repository.me();
      state = AuthState(
          mode: SessionMode.authenticated, user: user, onboarded: onboarded);
    } catch (error) {
      if (error is! ApiException || error.isUnauthenticated) {
        await _tokens.clearTokens();
      }
      state = AuthState(mode: SessionMode.guest, onboarded: onboarded);
    }
  }

  /// Called when the introduction is finished, so the router stops sending the
  /// user back to it.
  void completedOnboarding() =>
      state = AuthState(mode: state.mode, user: state.user, onboarded: true);

  void signedIn(AppUser user) => state = AuthState(
      mode: SessionMode.authenticated, user: user, onboarded: true);

  /// Re-read the user, after verification status or profile changes.
  Future<void> refreshUser() async {
    if (!state.isAuthenticated) return;
    try {
      state = AuthState(
        mode: SessionMode.authenticated,
        user: await _repository.me(),
        onboarded: state.onboarded,
      );
    } catch (_) {
      // Keep the last good user: a transient failure must not sign anyone out.
    }
  }

  void continueAsGuest() =>
      state = AuthState(mode: SessionMode.guest, onboarded: state.onboarded);

  Future<void> signOut() async {
    await _tokens.clearTokens();
    // Onboarding is not replayed on sign-out: the user has already chosen a
    // language, and resetting it would be a regression, not a fresh start.
    state = AuthState(mode: SessionMode.guest, onboarded: state.onboarded);
  }

  /// Called by the API client when the refresh token is dead.
  void forceSignOut() =>
      state = AuthState(mode: SessionMode.guest, onboarded: state.onboarded);
}

final authProvider = StateNotifierProvider<AuthController, AuthState>(
  (ref) => AuthController(
    ref.watch(authRepositoryProvider),
    ref.watch(tokenStoreProvider),
    ref.watch(apiClientProvider),
  ),
);

// --------------------------------------------------------------------------
// screen data
// --------------------------------------------------------------------------

final loadQueryProvider = StateProvider<LoadQuery>((ref) => const LoadQuery());

final loadsProvider = FutureProvider.autoDispose<List<CargoLoad>>((ref) async {
  final auth = ref.watch(authProvider);
  final query = ref.watch(loadQueryProvider);
  return ref
      .watch(loadsRepositoryProvider)
      .search(query, authenticated: auth.isAuthenticated);
});

final myLoadsProvider = FutureProvider.autoDispose<List<CargoLoad>>((ref) async {
  ref.watch(authProvider);
  return ref
      .watch(loadsRepositoryProvider)
      .search(const LoadQuery(status: null, mine: true));
});

final loadBidsProvider =
    FutureProvider.autoDispose.family<List<Bid>, String>((ref, loadId) async {
  ref.watch(authProvider);
  return ref.watch(loadsRepositoryProvider).bidsFor(loadId);
});

final myVehiclesProvider = FutureProvider.autoDispose<List<Vehicle>>((ref) async {
  ref.watch(authProvider);
  return ref.watch(vehiclesRepositoryProvider).mine();
});

final verificationProvider =
    FutureProvider.autoDispose<VerificationOverview>((ref) async {
  ref.watch(authProvider);
  return ref.watch(verificationRepositoryProvider).overview();
});

final listingQueryProvider =
    StateProvider<ListingQuery>((ref) => const ListingQuery());

/// One listing plus the truck behind it, for the market's detail screen.
///
/// Two calls rather than one denormalised payload: the listing carries the
/// offer (route, window, free space, rate) and the vehicle carries the specs,
/// and both endpoints already exist and are public.
/// One load, by id. Lives here rather than in the detail screen because the
/// edit form has to refresh it after saving.
final loadDetailProvider =
    FutureProvider.autoDispose.family<CargoLoad, String>((ref, id) async {
  final auth = ref.watch(authProvider);
  return ref
      .watch(loadsRepositoryProvider)
      .byId(id, authenticated: auth.isAuthenticated);
});

/// Ranked matches for a load. Running the engine is the point of opening the
/// screen, so this fires on first watch rather than behind a second tap.
final loadMatchesProvider =
    FutureProvider.autoDispose.family<MatchRun, String>((ref, loadId) async {
  ref.watch(authProvider);
  return ref.watch(loadsRepositoryProvider).findMatches(loadId);
});

final listingDetailProvider = FutureProvider.autoDispose
    .family<({VehicleListing listing, Vehicle vehicle}), String>((ref, id) async {
  final auth = ref.watch(authProvider);
  final repo = ref.watch(listingsRepositoryProvider);
  final listing = await repo.detail(id, authenticated: auth.isAuthenticated);
  final vehicle = await repo.vehicle(
    listing.vehicleId,
    authenticated: auth.isAuthenticated,
  );
  return (listing: listing, vehicle: vehicle);
});

final listingsProvider =
    FutureProvider.autoDispose.family<List<VehicleListing>, bool>((ref, mine) async {
  final auth = ref.watch(authProvider);
  final q = ref.watch(listingQueryProvider);
  return ref.watch(listingsRepositoryProvider).search(
        q: q.q,
        originCity: q.originCity,
        destCity: q.destCity,
        vType: q.vType,
        minCapacityKg: q.minCapacityKg,
        sort: q.sort,
        mine: mine,
        authenticated: auth.isAuthenticated,
      );
});

final tripsProvider =
    FutureProvider.autoDispose.family<List<Trip>, String>((ref, scope) async {
  ref.watch(authProvider);
  return ref.watch(tripsRepositoryProvider).list(scope: scope);
});

final notificationsProvider = FutureProvider.autoDispose<
    ({List<AppNotification> items, int unread})>((ref) async {
  ref.watch(authProvider);
  return ref.watch(notificationsRepositoryProvider).list();
});

final publicStatsProvider = FutureProvider<Map<String, dynamic>>(
  (ref) => ref.watch(analyticsRepositoryProvider).public(),
);
