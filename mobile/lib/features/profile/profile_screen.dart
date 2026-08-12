import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// Account, language, and the way out.
///
/// Also the guest's entry point to signing up, which is why it appears in the
/// guest tab bar at all — everything else on it would be empty.
class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final user = auth.user;

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !embedded,
        title: Text(l.profileTitle),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (user == null)
            _GuestCard()
          else
            _AccountCard(user: user),
          const SizedBox(height: 20),
          const _LanguageCard(),
          if (user != null) ...[
            const SizedBox(height: 20),
            // Verification is a driver's business: the documents are a driving
            // licence and a truck's papers. A shipper or a logistician has
            // neither, and following this row landed them on a screen asking
            // for both, with a submit button that could never enable.
            if (user.hasRole('CARRIER'))
              _Tile(
                icon: Icons.verified_user_outlined,
                label: l.profileVerification,
                trailing: StatusPill(
                  label: Labels.verification(context, user.verificationStatus),
                  tone: Labels.verificationTone(user.verificationStatus),
                ),
                onTap: () => context.push('/verification'),
              ),
            if (user.hasRole('CARRIER'))
              _Tile(
                icon: Icons.local_shipping_outlined,
                label: l.profileMyVehicles,
                onTap: () => context.push('/vehicles'),
              ),
            _Tile(
              icon: Icons.edit_outlined,
              label: l.profileName,
              onTap: () => _editProfile(context, ref, user),
            ),
            const SizedBox(height: 20),
            OutlinedButton.icon(
              onPressed: () => _confirmSignOut(context, ref),
              icon: const Icon(Icons.logout, size: 18),
              label: Text(l.actionSignOut),
            ),
          ],
        ],
      ),
    );
  }

  Future<void> _confirmSignOut(BuildContext context, WidgetRef ref) async {
    final l = L.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppTheme.surface,
        title: Text(l.profileSignOutConfirm),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(l.actionCancel),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(l.actionSignOut,
                style: const TextStyle(color: AppTheme.danger)),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await ref.read(authProvider.notifier).signOut();
    }
  }

  void _editProfile(BuildContext context, WidgetRef ref, AppUser user) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.background,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => _EditSheet(user: user),
    );
  }
}

class _GuestCard extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.surfaceHigh),
      ),
      child: Column(
        children: [
          const Icon(Icons.person_outline, size: 42, color: AppTheme.muted),
          const SizedBox(height: 12),
          Text(l.guestBannerTitle,
              style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          Text(l.guestBannerBody,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppTheme.muted, fontSize: 12)),
          const SizedBox(height: 16),
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              // A guest signing up has never seen the role step — onboarding only runs on
      // a first launch, and "Browse as guest" skips past it. Sending them
      // straight to /login created the account with the server's default role,
      // so a driver landed on the shipper dashboard with no truck, no bidding,
      // and no way back to the question.
      onPressed: () => context.push('/onboarding/role'),
              child: Text(l.actionSignIn),
            ),
          ),
        ],
      ),
    );
  }
}

class _AccountCard extends StatelessWidget {
  const _AccountCard({required this.user});

  final AppUser user;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.surfaceHigh),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 26,
            backgroundColor: AppTheme.accent.withValues(alpha: 0.16),
            child: Text(
              user.fullName.isEmpty ? '?' : user.fullName.characters.first.toUpperCase(),
              style: const TextStyle(
                  color: AppTheme.accent, fontSize: 20, fontWeight: FontWeight.w700),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(user.fullName,
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                const SizedBox(height: 2),
                Text(user.phone,
                    style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
                if (user.companyName != null) ...[
                  const SizedBox(height: 2),
                  Text(user.companyName!,
                      style: const TextStyle(color: AppTheme.muted, fontSize: 12)),
                ],
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  children: [
                    for (final role in user.roles)
                      StatusPill(
                          label: Labels.role(context, role), tone: StatusTone.info),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _LanguageCard extends ConsumerWidget {
  const _LanguageCard();

  static const _names = {'uz': "O'zbekcha", 'ru': 'Русский', 'en': 'English'};

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final current = ref.watch(localeProvider);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(l.profileLanguage,
            style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
        const SizedBox(height: 8),
        SegmentedButton<String>(
          segments: [
            for (final entry in _names.entries)
              ButtonSegment(value: entry.key, label: Text(entry.value)),
          ],
          selected: {current.languageCode},
          onSelectionChanged: (value) async {
            final code = value.first;
            await ref.read(localeProvider.notifier).set(Locale(code));
            // Mirror the choice onto the account, so server-composed pushes
            // arrive in the language the user reads.
            if (ref.read(authProvider).isAuthenticated) {
              try {
                await ref.read(authRepositoryProvider).updateProfile({'locale': code});
                await ref.read(authProvider.notifier).refreshUser();
              } catch (_) {
                // The local choice already applied; a failed sync is not worth
                // interrupting the user for.
              }
            }
          },
        ),
      ],
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile({
    required this.icon,
    required this.label,
    required this.onTap,
    this.trailing,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(icon, size: 20, color: AppTheme.muted),
      title: Text(label, style: const TextStyle(fontSize: 14)),
      trailing: trailing ??
          const Icon(Icons.chevron_right, size: 20, color: AppTheme.muted),
      onTap: onTap,
    );
  }
}

class _EditSheet extends ConsumerStatefulWidget {
  const _EditSheet({required this.user});

  final AppUser user;

  @override
  ConsumerState<_EditSheet> createState() => _EditSheetState();
}

class _EditSheetState extends ConsumerState<_EditSheet> {
  late final _name = TextEditingController(text: widget.user.fullName);
  late final _company = TextEditingController(text: widget.user.companyName ?? '');
  bool _busy = false;

  @override
  void dispose() {
    _name.dispose();
    _company.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final l = L.of(context);
    setState(() => _busy = true);
    try {
      await ref.read(authRepositoryProvider).updateProfile({
        'full_name': _name.text.trim(),
        'company_name': _company.text.trim().isEmpty ? null : _company.text.trim(),
      });
      await ref.read(authProvider.notifier).refreshUser();
      if (!mounted) return;
      Navigator.of(context).pop();
      showSuccess(context, l.profileSaved);
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);

    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(l.profileTitle,
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          const SizedBox(height: 16),
          TextField(
            controller: _name,
            decoration: InputDecoration(labelText: l.profileName),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _company,
            decoration: InputDecoration(labelText: l.profileCompany),
          ),
          const SizedBox(height: 20),
          FilledButton(
            onPressed: _busy ? null : _save,
            child: _busy
                ? const SizedBox(
                    height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(l.actionSave),
          ),
        ],
      ),
    );
  }
}
