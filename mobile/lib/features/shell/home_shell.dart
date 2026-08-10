import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../dashboard/driver_dashboard.dart';
import '../dashboard/logistician_dashboard.dart';
import '../dashboard/shipper_dashboard.dart';
import '../listings/listings_screen.dart';
import '../loads/loads_screen.dart';
import '../notifications/notifications_screen.dart';
import '../profile/profile_screen.dart';
import '../trips/trips_screen.dart';

/// The tabbed home, with a bar that changes by role.
///
/// A driver and a cargo owner use this platform for opposite reasons: one is
/// looking for work and reporting progress, the other is spending money and
/// watching where their cargo is. Giving them the same five tabs would make
/// both experiences worse, so the bar is derived from role rather than being
/// one fixed set with disabled entries.
class HomeShell extends ConsumerStatefulWidget {
  const HomeShell({super.key});

  @override
  ConsumerState<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends ConsumerState<HomeShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final tabs = _tabsFor(auth, l);

    // A role change (signing in as a driver after browsing as a guest) can
    // shorten the bar; without clamping, a stale index would crash the build.
    final index = _index.clamp(0, tabs.length - 1);

    return Scaffold(
      body: IndexedStack(
        index: index,
        // Expand, not the default loose fit. Each tab is a Scaffold, and under
        // loose constraints its body collapsed to zero height — the app bar
        // still drew, so every tab looked like it had loaded and then rendered
        // nothing at all.
        sizing: StackFit.expand,
        children: [for (final tab in tabs) tab.screen],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (next) => setState(() => _index = next),
        destinations: [
          for (final tab in tabs)
            NavigationDestination(
              icon: Icon(tab.icon),
              selectedIcon: Icon(tab.selectedIcon),
              label: tab.label,
            ),
        ],
      ),
    );
  }

  List<_Tab> _tabsFor(AuthState auth, L l) {
    // Guests get browse-only tabs. No "my loads", no profile — there is nothing
    // behind them yet, and an empty tab that always says "sign in" is worse
    // than not offering it.
    if (!auth.isAuthenticated) {
      return [
        _Tab(l.navCargo, Icons.inventory_2_outlined, Icons.inventory_2, const LoadsScreen()),
        _Tab(l.navTrucks, Icons.local_shipping_outlined, Icons.local_shipping,
            const ListingsScreen(embedded: true)),
        _Tab(l.navProfile, Icons.person_outline, Icons.person, const ProfileScreen(embedded: true)),
      ];
    }

    return switch (auth.role) {
      'CARRIER' => [
          _Tab(l.navHome, Icons.dashboard_outlined, Icons.dashboard, const DriverDashboard()),
          _Tab(l.navSearch, Icons.search, Icons.search, const LoadsScreen()),
          _Tab(l.navTrips, Icons.route_outlined, Icons.route, const TripsScreen(scope: 'carrier')),
          _Tab(l.navAlerts, Icons.notifications_outlined, Icons.notifications,
              const NotificationsScreen(embedded: true)),
          _Tab(l.navProfile, Icons.person_outline, Icons.person,
              const ProfileScreen(embedded: true)),
        ],
      'LOGISTICIAN' => [
          _Tab(l.navHome, Icons.hub_outlined, Icons.hub, const LogisticianDashboard()),
          _Tab(l.navCargo, Icons.inventory_2_outlined, Icons.inventory_2, const LoadsScreen()),
          _Tab(l.navTrucks, Icons.local_shipping_outlined, Icons.local_shipping,
              const ListingsScreen(embedded: true)),
          _Tab(l.navAlerts, Icons.notifications_outlined, Icons.notifications,
              const NotificationsScreen(embedded: true)),
          _Tab(l.navProfile, Icons.person_outline, Icons.person,
              const ProfileScreen(embedded: true)),
        ],
      _ => [
          _Tab(l.navHome, Icons.dashboard_outlined, Icons.dashboard, const ShipperDashboard()),
          _Tab(l.navTrucks, Icons.local_shipping_outlined, Icons.local_shipping,
              const ListingsScreen(embedded: true)),
          _Tab(l.navTrips, Icons.radar_outlined, Icons.radar, const TripsScreen(scope: 'shipper')),
          _Tab(l.navAlerts, Icons.notifications_outlined, Icons.notifications,
              const NotificationsScreen(embedded: true)),
          _Tab(l.navProfile, Icons.person_outline, Icons.person,
              const ProfileScreen(embedded: true)),
        ],
    };
  }
}

class _Tab {
  const _Tab(this.label, this.icon, this.selectedIcon, this.screen);

  final String label;
  final IconData icon;
  final IconData selectedIcon;
  final Widget screen;
}

/// The sign-up banner, shown above content a guest can read but not act on.
///
/// Wraps the shared widget only to keep routing out of it, so `GuestBanner`
/// stays usable from anywhere without depending on go_router.
class SignUpPrompt extends ConsumerWidget {
  const SignUpPrompt({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (ref.watch(authProvider).isAuthenticated) return const SizedBox.shrink();
    // See ProfileScreen: a guest has never been asked which side of the
    // marketplace they are on, so sign-up goes through the role step.
    return GuestBanner(onSignUp: () => context.push('/onboarding/role'));
  }
}
