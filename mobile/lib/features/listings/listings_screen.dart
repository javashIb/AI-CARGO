import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../shell/home_shell.dart';
import 'listing_card.dart';

/// Available trucks. Public, like the cargo list.
///
/// `embedded` drops the back button when the screen sits inside the tab bar
/// rather than being pushed — a back arrow that pops nothing is a dead control.
class ListingsScreen extends ConsumerStatefulWidget {
  const ListingsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  ConsumerState<ListingsScreen> createState() => _ListingsScreenState();
}

class _ListingsScreenState extends ConsumerState<ListingsScreen> {
  bool _mineOnly = false;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final listings = ref.watch(listingsProvider(_mineOnly));
    final isDriver = auth.user?.hasRole('CARRIER') ?? false;

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !widget.embedded,
        title: Text(l.listingsTitle),
        bottom: isDriver
            ? PreferredSize(
                preferredSize: const Size.fromHeight(46),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
                  child: SegmentedButton<bool>(
                    segments: [
                      ButtonSegment(value: false, label: Text(l.listingsTitle)),
                      ButtonSegment(value: true, label: Text(l.profileMyVehicles)),
                    ],
                    selected: {_mineOnly},
                    onSelectionChanged: (value) =>
                        setState(() => _mineOnly = value.first),
                  ),
                ),
              )
            : null,
      ),
      floatingActionButton: isDriver
          ? FloatingActionButton.extended(
              onPressed: () => context.push('/listings/new'),
              icon: const Icon(Icons.add),
              label: Text(l.listingPublish),
            )
          : null,
      body: Column(
        children: [
          if (!widget.embedded || !auth.isAuthenticated) const SignUpPrompt(),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () async => ref.invalidate(listingsProvider(_mineOnly)),
              child: listings.when(
                loading: () => const SkeletonList(),
                error: (error, _) => ErrorView(
                  error: error,
                  onRetry: () => ref.invalidate(listingsProvider(_mineOnly)),
                ),
                data: (items) => items.isEmpty
                    ? EmptyView(
                        icon: Icons.local_shipping_outlined,
                        message: l.emptyGeneric,
                        action: isDriver && _mineOnly
                            ? FilledButton(
                                onPressed: () => context.push('/listings/new'),
                                child: Text(l.listingPublish),
                              )
                            : null,
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
                        itemCount: items.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 12),
                        itemBuilder: (_, index) => ListingCard(
                          listing: items[index],
                          onCancel: _mineOnly
                              ? () async {
                                  try {
                                    await ref
                                        .read(listingsRepositoryProvider)
                                        .cancel(items[index].id);
                                    ref.invalidate(listingsProvider(true));
                                  } catch (error) {
                                    if (context.mounted) showApiError(context, error);
                                  }
                                }
                              : null,
                        ),
                      ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
