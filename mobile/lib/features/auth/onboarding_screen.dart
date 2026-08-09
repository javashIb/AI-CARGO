import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';

/// First launch: pick a language, then say who you are.
///
/// Language comes first, and it is pre-selected from the device — asking in a
/// language the user may not read would be a poor first impression. Role is a
/// preference, not a permission: it decides which dashboard they land on, while
/// the account's actual roles come from the server.
class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  int _step = 0;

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
              const SizedBox(height: 24),
              const Text(
                'AI-CARGO',
                style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 2,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                l.tagline,
                style: const TextStyle(color: AppTheme.muted, height: 1.5),
              ),
              const SizedBox(height: 40),
              Expanded(
                child: _step == 0 ? _LanguageStep(onDone: _next) : const _RoleStep(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _next() => setState(() => _step = 1);
}

class _LanguageStep extends ConsumerWidget {
  const _LanguageStep({required this.onDone});

  final VoidCallback onDone;

  static const _names = {'uz': "O'zbekcha", 'ru': 'Русский', 'en': 'English'};

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final current = ref.watch(localeProvider);

    return Column(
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
        FilledButton(onPressed: onDone, child: Text(l.actionContinue)),
      ],
    );
  }
}

class _RoleStep extends ConsumerWidget {
  const _RoleStep();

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

    return Column(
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
