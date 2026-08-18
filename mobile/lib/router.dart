import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'core/providers.dart';
import 'features/auth/login_screen.dart';
import 'features/auth/onboarding_screen.dart';
import 'features/documents/verification_screen.dart';
import 'features/listings/listing_detail_screen.dart';
import 'features/listings/listing_form_screen.dart';
import 'features/listings/listings_screen.dart';
import 'features/loads/load_detail_screen.dart';
import 'core/models/models.dart';
import 'features/loads/load_form_screen.dart';
import 'features/matches/matches_screen.dart';
import 'features/notifications/notifications_screen.dart';
import 'features/profile/profile_screen.dart';
import 'features/shell/home_shell.dart';
import 'features/trips/trip_detail_screen.dart';
import 'features/vehicles/vehicle_form_screen.dart';
import 'features/vehicles/vehicles_screen.dart';

/// Routes, and the one rule that decides where an unauthenticated user lands.
///
/// Guest mode is a first-class state, not a locked door: browsing cargo and
/// trucks is allowed without an account, and only the screens that *act* —
/// posting, bidding, uploading — redirect to sign-in. That is what lets a
/// sceptical driver evaluate the marketplace before handing over a phone
/// number.
/// Built exactly once.
///
/// It used to `ref.watch(authProvider)`, which meant every session change —
/// including the unknown→guest transition that happens a few hundred
/// milliseconds after launch — constructed a whole new GoRouter and remounted
/// the screen the user was looking at. Redirects re-run through
/// `refreshListenable` instead, and the current session is read inside the
/// callback, so navigation reacts to auth without the router being rebuilt.
final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/',
    // Redirects re-run when the session changes, so signing in or out moves the
    // user without any screen having to push a route itself.
    refreshListenable: _AuthListenable(ref),
    redirect: (context, state) {
      final auth = ref.read(authProvider);
      final path = state.matchedLocation;

      // Hold on the splash until the stored token has been checked. Routing on
      // an unknown session would flash the sign-in screen at a user who is in
      // fact already signed in.
      if (auth.mode == SessionMode.unknown) {
        return path == '/' ? null : '/';
      }

      // First launch goes through the introduction: it is where the language
      // and the role are chosen, and it was previously unreachable — the app
      // went straight from the splash to the tab bar.
      if (!auth.onboarded) {
        return path.startsWith('/onboarding') ? null : '/onboarding';
      }

      if (path == '/') return '/home';

      const actionOnly = ['/loads/new', '/listings/new', '/vehicles', '/verification', '/profile'];
      if (!auth.isAuthenticated && actionOnly.any(path.startsWith)) {
        return '/login';
      }
      if (auth.isAuthenticated &&
          (path == '/login' || path.startsWith('/onboarding'))) {
        return '/home';
      }
      return null;
    },
    routes: [
      GoRoute(path: '/', builder: (_, __) => const _Splash()),
      // Three routes, not one screen with a step counter — see the note in
      // onboarding_screen.dart for why that distinction matters.
      GoRoute(
        path: '/onboarding',
        builder: (_, __) => const LanguageStepScreen(),
        routes: [
          GoRoute(path: 'intro', builder: (_, __) => const IntroductionStepScreen()),
          GoRoute(path: 'role', builder: (_, __) => const RoleStepScreen()),
        ],
      ),
      GoRoute(path: '/login', builder: (_, __) => const LoginScreen()),
      GoRoute(path: '/home', builder: (_, __) => const HomeShell()),
      GoRoute(
        path: '/loads/new',
        builder: (_, __) => const LoadFormScreen(),
      ),
      GoRoute(
        path: '/loads/:id/edit',
        // The load travels with the navigation: the detail screen already has
        // it, and refetching would blank the form for a beat on a slow link.
        builder: (_, state) => LoadFormScreen(load: state.extra as CargoLoad?),
      ),
      GoRoute(
        path: '/loads/:id/matches',
        builder: (_, state) =>
            MatchesScreen(loadId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/loads/:id',
        builder: (_, state) => LoadDetailScreen(loadId: state.pathParameters['id']!),
      ),
      GoRoute(path: '/listings', builder: (_, __) => const ListingsScreen()),
      GoRoute(path: '/listings/new', builder: (_, __) => const ListingFormScreen()),
      GoRoute(
        path: '/listings/:id',
        builder: (_, state) =>
            ListingDetailScreen(listingId: state.pathParameters['id']!),
      ),
      GoRoute(path: '/vehicles', builder: (_, __) => const VehiclesScreen()),
      GoRoute(path: '/vehicles/new', builder: (_, __) => const VehicleFormScreen()),
      GoRoute(path: '/verification', builder: (_, __) => const VerificationScreen()),
      GoRoute(
        path: '/trips/:id',
        builder: (_, state) => TripDetailScreen(tripId: state.pathParameters['id']!),
      ),
      GoRoute(path: '/notifications', builder: (_, __) => const NotificationsScreen()),
      GoRoute(path: '/profile', builder: (_, __) => const ProfileScreen()),
    ],
  );
});

/// Bridges Riverpod's auth state to go_router's Listenable-based refresh.
class _AuthListenable extends ChangeNotifier {
  _AuthListenable(Ref ref) {
    ref.listen(authProvider, (_, __) => notifyListeners());
  }
}

class _Splash extends StatelessWidget {
  const _Splash();

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              'AI-CARGO',
              style: TextStyle(
                fontSize: 30,
                fontWeight: FontWeight.w700,
                letterSpacing: 2,
              ),
            ),
            SizedBox(height: 24),
            SizedBox(
              width: 22,
              height: 22,
              child: CircularProgressIndicator(strokeWidth: 2),
            ),
          ],
        ),
      ),
    );
  }
}
