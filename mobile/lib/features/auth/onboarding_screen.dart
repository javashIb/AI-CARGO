import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';

/// First launch: choose a language, read what the product does, say who you are.
///
/// Each step is its own route rather than a swapped subtree behind one widget.
/// That is not cosmetic: when the steps shared a single Scaffold, the primary
/// button of every step sat at the same screen position, so a tap that arrived
/// while the tree was being swapped could be attributed to the *next* step's
/// button and skip it. Driving it on a device advanced three screens on one
/// tap. A route transition absorbs pointers while it animates, which removes
/// that whole class of failure instead of guarding against one symptom.
///
/// Language comes first and is pre-selected from the device — asking in a
/// language the user may not read would be a poor first impression. Role is a
/// preference, not a permission: it decides which dashboard they land on, while
/// the account's real roles come from the server.
class OnboardingScaffold extends StatelessWidget {
  const OnboardingScaffold({super.key, required this.step, required this.child});

  /// 0-based, for the progress indicator.
  final int step;
  final Widget child;

  static const stepCount = 3;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);

    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 16),
              Row(
                children: [
                  const Text(
                    'AI-CARGO',
                    style: TextStyle(
                      fontSize: 26,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 2,
                    ),
                  ),
                  const Spacer(),
                  // A progress hint, so the user can see this is short.
                  for (var i = 0; i < stepCount; i++)
                    Container(
                      width: 18,
                      height: 3,
                      margin: const EdgeInsets.only(left: 4),
                      decoration: BoxDecoration(
                        color: i <= step ? AppTheme.accent : AppTheme.surfaceHigh,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                l.tagline,
                style: const TextStyle(color: AppTheme.muted, height: 1.5),
              ),
              const SizedBox(height: 32),
              Expanded(child: child),
            ],
          ),
        ),
      ),
    );
  }
}

class LanguageStepScreen extends ConsumerWidget {
  const LanguageStepScreen({super.key});

  static const _names = {'uz': "O'zbekcha", 'ru': 'Русский', 'en': 'English'};

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final current = ref.watch(localeProvider);

    return OnboardingScaffold(
      step: 0,
      child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(l.chooseLanguage,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
        const SizedBox(height: 16),
        for (final entry in _names.entries)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: _SelectableCard(
              selected: current.languageCode == entry.key,
              title: entry.value,
              onTap: () => ref.read(localeProvider.notifier).set(Locale(entry.key)),
            ),
          ),
        const Spacer(),
        FilledButton(
          onPressed: () => context.push('/onboarding/intro'),
          child: Text(l.actionContinue),
        ),
        ],
      ),
    );
  }
}

/// What the product does, in three lines, before asking for anything.
class IntroductionStepScreen extends ConsumerWidget {
  const IntroductionStepScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);

    return OnboardingScaffold(
      step: 1,
      child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(l.onboardingTitle,
            style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        Text(l.onboardingSubtitle,
            style: const TextStyle(color: AppTheme.muted, height: 1.5)),
        const SizedBox(height: 28),
        _Point(icon: Icons.search, text: l.introFindWork),
        _Point(icon: Icons.route_outlined, text: l.introBackhaul),
        _Point(icon: Icons.verified_user_outlined, text: l.introVerified),
        const Spacer(),
        FilledButton(
          onPressed: () => context.push('/onboarding/role'),
          child: Text(l.actionContinue),
        ),
        const SizedBox(height: 8),
        TextButton(
          onPressed: () => context.pop(),
          child: Text(l.chooseLanguage),
        ),
        ],
      ),
    );
  }
}

class _Point extends StatelessWidget {
  const _Point({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 20, color: AppTheme.accent),
          const SizedBox(width: 14),
          Expanded(
            child: Text(text, style: const TextStyle(fontSize: 14, height: 1.4)),
          ),
        ],
      ),
    );
  }
}

class RoleStepScreen extends ConsumerWidget {
  const RoleStepScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);

    Future<void> choose(String role, {required bool guest}) async {
      final store = ref.read(tokenStoreProvider);
      await store.savePreferredRole(role);
      await store.setOnboarded();
      if (!context.mounted) return;
      // Tell the session first: the router redirects back here while
      // `onboarded` is false, so navigating before this would bounce.
      ref.read(authProvider.notifier).completedOnboarding();
      if (guest) {
        ref.read(authProvider.notifier).continueAsGuest();
        context.go('/home');
      } else {
        context.go('/login');
      }
    }

    return OnboardingScaffold(
      step: 2,
      child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(l.chooseRole,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
        const SizedBox(height: 16),
        _SelectableCard(
          selected: false,
          title: l.roleDriver,
          subtitle: l.roleDriverHint,
          icon: Icons.local_shipping_outlined,
          onTap: () => choose('CARRIER', guest: false),
        ),
        const SizedBox(height: 10),
        _SelectableCard(
          selected: false,
          title: l.roleShipper,
          subtitle: l.roleShipperHint,
          icon: Icons.inventory_2_outlined,
          onTap: () => choose('SHIPPER', guest: false),
        ),
        const SizedBox(height: 10),
        _SelectableCard(
          selected: false,
          title: l.roleLogistician,
          subtitle: l.roleLogisticianHint,
          icon: Icons.hub_outlined,
          onTap: () => choose('LOGISTICIAN', guest: false),
        ),
        const Spacer(),
        // Guest mode is offered as plainly as the others: hiding it behind
        // "skip" implies the product has something to hide before signup.
        OutlinedButton.icon(
          onPressed: () => choose('GUEST', guest: true),
          icon: const Icon(Icons.visibility_outlined, size: 18),
          label: Text(l.roleGuest),
        ),
        ],
      ),
    );
  }
}

class _SelectableCard extends StatelessWidget {
  const _SelectableCard({
    required this.selected,
    required this.title,
    required this.onTap,
    this.subtitle,
    this.icon,
  });

  final bool selected;
  final String title;
  final String? subtitle;
  final IconData? icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: selected ? AppTheme.accent.withValues(alpha: 0.08) : AppTheme.surface,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: selected ? AppTheme.accent : AppTheme.surfaceHigh,
            width: selected ? 1.5 : 1,
          ),
        ),
        child: Row(
          children: [
            if (icon != null) ...[
              Icon(icon, color: selected ? AppTheme.accent : AppTheme.muted),
              const SizedBox(width: 14),
            ],
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title,
                      style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
                  if (subtitle != null) ...[
                    const SizedBox(height: 2),
                    Text(subtitle!,
                        style: const TextStyle(color: AppTheme.muted, fontSize: 12)),
                  ],
                ],
              ),
            ),
            if (selected) const Icon(Icons.check_circle, color: AppTheme.accent, size: 20),
          ],
        ),
      ),
    );
  }
}
