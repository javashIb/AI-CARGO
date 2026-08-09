import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/format.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// The in-app inbox.
///
/// Notifications live in the database, not only in a push payload, because push
/// is unreliable: a driver whose phone was off when their approval came through
/// must still find out. Tapping one routes on its `payload`, not on its text.
class NotificationsScreen extends ConsumerWidget {
  const NotificationsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final locale = ref.watch(localeProvider).languageCode;
    final inbox = ref.watch(notificationsProvider);

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !embedded,
        title: Text(l.notificationsTitle),
        actions: [
          inbox.maybeWhen(
            data: (data) => data.unread == 0
                ? const SizedBox.shrink()
                : TextButton(
                    onPressed: () async {
                      await ref.read(notificationsRepositoryProvider).markAllRead();
                      ref.invalidate(notificationsProvider);
                    },
                    child: Text(l.notificationsMarkAllRead),
                  ),
            orElse: () => const SizedBox.shrink(),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(notificationsProvider),
        child: inbox.when(
          loading: () => const SkeletonList(height: 76),
          error: (error, _) => ErrorView(
            error: error,
            onRetry: () => ref.invalidate(notificationsProvider),
          ),
          data: (data) => data.items.isEmpty
              ? EmptyView(
                  icon: Icons.notifications_none,
                  message: l.notificationsEmpty,
                )
              : ListView.separated(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  itemCount: data.items.length,
                  separatorBuilder: (_, __) => const Divider(height: 1),
                  itemBuilder: (_, index) {
                    final item = data.items[index];
                    return ListTile(
                      leading: Container(
                        width: 38,
                        height: 38,
                        decoration: BoxDecoration(
                          color: _tone(item.kind).withValues(alpha: 0.14),
                          shape: BoxShape.circle,
                        ),
                        child: Icon(_icon(item.kind),
                            size: 18, color: _tone(item.kind)),
                      ),
                      title: Text(
                        item.title,
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight:
                              item.isUnread ? FontWeight.w700 : FontWeight.w500,
                        ),
                      ),
                      subtitle: Text(
                        item.body,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(color: AppTheme.muted, fontSize: 12),
                      ),
                      trailing: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            Fmt.relative(item.createdAt, locale: locale),
                            style: const TextStyle(color: AppTheme.muted, fontSize: 11),
                          ),
                          if (item.isUnread) ...[
                            const SizedBox(height: 6),
                            Container(
                              width: 8,
                              height: 8,
                              decoration: const BoxDecoration(
                                color: AppTheme.accent,
                                shape: BoxShape.circle,
                              ),
                            ),
                          ],
                        ],
                      ),
                      onTap: () async {
                        if (item.isUnread) {
                          await ref
                              .read(notificationsRepositoryProvider)
                              .markRead(item.id);
                          ref.invalidate(notificationsProvider);
                        }
                        if (context.mounted) _follow(context, item);
                      },
                    );
                  },
                ),
        ),
      ),
    );
  }

  /// Route on the structured payload rather than parsing the message.
  void _follow(BuildContext context, AppNotification item) {
    final screen = item.payload['screen']?.toString();
    final id = item.payload['id']?.toString();
    switch (screen) {
      case 'load' when id != null:
        context.push('/loads/$id');
      case 'trip' when id != null:
        context.push('/trips/$id');
      case 'verification':
        context.push('/verification');
      case 'vehicle':
        context.push('/vehicles');
    }
  }

  IconData _icon(String kind) => switch (kind) {
        'VERIFICATION_APPROVED' => Icons.verified_outlined,
        'VERIFICATION_REJECTED' => Icons.gpp_bad_outlined,
        'NEW_MATCH' => Icons.auto_awesome_outlined,
        'NEW_BID' || 'BID_ACCEPTED' => Icons.gavel_outlined,
        'TRIP_STATUS' => Icons.route_outlined,
        _ => Icons.info_outline,
      };

  Color _tone(String kind) => switch (kind) {
        'VERIFICATION_APPROVED' || 'BID_ACCEPTED' => AppTheme.accent,
        'VERIFICATION_REJECTED' => AppTheme.danger,
        'NEW_MATCH' || 'NEW_BID' => AppTheme.warning,
        _ => AppTheme.route,
      };
}
