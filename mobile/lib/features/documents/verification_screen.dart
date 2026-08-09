import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_image_compress/flutter_image_compress.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';

import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// Upload documents and submit for review.
///
/// The whole screen is driven by what the server says is missing, so the app
/// never has to keep its own copy of the rules. `can_submit` comes from the
/// same call, which means the submit button is enabled exactly when the server
/// would accept it.
class VerificationScreen extends ConsumerWidget {
  const VerificationScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final overview = ref.watch(verificationProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l.verificationTitle)),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(verificationProvider);
          await ref.read(authProvider.notifier).refreshUser();
        },
        child: overview.when(
          loading: () => const SkeletonList(count: 3, height: 140),
          error: (error, _) => ErrorView(
            error: error,
            onRetry: () => ref.invalidate(verificationProvider),
          ),
          data: (data) => ListView(
            padding: const EdgeInsets.all(16),
            children: [
              _Section(
                title: l.roleDriver,
                state: data.driver,
                vehicleId: null,
              ),
              for (final vehicle in data.vehicles) ...[
                const SizedBox(height: 20),
                _Section(
                  title: vehicle.plateNumber ?? l.vehicleTitle,
                  state: vehicle,
                  vehicleId: vehicle.vehicleId,
                ),
              ],
              if (data.vehicles.isEmpty) ...[
                const SizedBox(height: 20),
                Text(l.driverNoVehicle,
                    style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _Section extends ConsumerStatefulWidget {
  const _Section({required this.title, required this.state, required this.vehicleId});

  final String title;
  final VerificationState state;
  final String? vehicleId;

  @override
  ConsumerState<_Section> createState() => _SectionState();
}

class _SectionState extends ConsumerState<_Section> {
  DocumentKind? _uploading;
  bool _submitting = false;

  /// Required slots, which differ between a person and a truck.
  List<DocumentKind> get _slots => widget.vehicleId == null
      ? const [DocumentKind.driverLicense]
      : const [
          DocumentKind.vehiclePhoto,
          DocumentKind.techPassportFront,
          DocumentKind.techPassportBack,
        ];

  Future<void> _pick(DocumentKind kind) async {
    final l = L.of(context);
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      backgroundColor: AppTheme.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: Text(l.docTakePhoto),
              onTap: () => Navigator.pop(context, ImageSource.camera),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: Text(l.docFromGallery),
              onTap: () => Navigator.pop(context, ImageSource.gallery),
            ),
          ],
        ),
      ),
    );
    if (source == null) return;

    final picked = await ImagePicker().pickImage(
      source: source,
      // Downscale at capture time as a first pass; the compressor below does
      // the real work. A 12 MP photo of a passport is no more legible than a
      // 1600 px one, and it is twenty times the bytes over a rural connection.
      maxWidth: 1600,
      imageQuality: 90,
    );
    if (picked == null || !mounted) return;

    setState(() => _uploading = kind);
    try {
      final file = await _compress(File(picked.path));
      await ref.read(documentsRepositoryProvider).upload(
            file: file,
            kind: kind,
            vehicleId: widget.vehicleId,
          );
      if (!mounted) return;
      ref.invalidate(verificationProvider);
      showSuccess(context, l.actionSave);
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _uploading = null);
    }
  }

  /// Shrink to something a serverless function will accept.
  ///
  /// Uploads are proxied through the API, which has a request-body ceiling well
  /// below what a phone camera produces. Compressing here rather than raising
  /// that ceiling also means a faster upload on the connection the driver
  /// actually has.
  Future<File> _compress(File source) async {
    final directory = await getTemporaryDirectory();
    final target =
        '${directory.path}/doc_${DateTime.now().millisecondsSinceEpoch}.jpg';
    final result = await FlutterImageCompress.compressAndGetFile(
      source.absolute.path,
      target,
      quality: 80,
      minWidth: 1280,
      minHeight: 720,
    );
    return result == null ? source : File(result.path);
  }

  Future<void> _submit() async {
    final l = L.of(context);
    setState(() => _submitting = true);
    try {
      final repository = ref.read(verificationRepositoryProvider);
      if (widget.vehicleId == null) {
        await repository.submitDriver();
      } else {
        await repository.submitVehicle(widget.vehicleId!);
      }
      if (!mounted) return;
      ref.invalidate(verificationProvider);
      await ref.read(authProvider.notifier).refreshUser();
      if (mounted) showSuccess(context, l.verificationPendingBody);
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final state = widget.state;
    final missing = state.missingDocuments.toSet();
    final uploaded = _slots.length - missing.length;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.surfaceHigh),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(widget.title,
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
              ),
              StatusPill(
                label: Labels.verification(context, state.status),
                tone: Labels.verificationTone(state.status),
              ),
            ],
          ),
          if (state.status == VerificationStatus.rejected &&
              state.rejectionReason != null) ...[
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.danger.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Text(
                l.verificationRejectedBody(state.rejectionReason!),
                style: const TextStyle(color: AppTheme.danger, fontSize: 12),
              ),
            ),
          ],
          const SizedBox(height: 14),
          Text(
            l.verificationDocumentsProgress(uploaded, _slots.length),
            style: const TextStyle(color: AppTheme.muted, fontSize: 12),
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: _slots.isEmpty ? 1 : uploaded / _slots.length,
              minHeight: 5,
              backgroundColor: AppTheme.surfaceHigh,
              valueColor: const AlwaysStoppedAnimation(AppTheme.accent),
            ),
          ),
          const SizedBox(height: 14),
          for (final slot in _slots)
            _DocumentRow(
              label: Labels.document(context, slot),
              uploaded: !missing.contains(slot),
              busy: _uploading == slot,
              // Locked while under review: replacing a scan mid-review would
              // change what the reviewer is looking at.
              enabled: state.status != VerificationStatus.pending,
              onTap: () => _pick(slot),
            ),
          const SizedBox(height: 8),
          if (state.status == VerificationStatus.approved)
            Text(l.verificationApprovedBody,
                style: const TextStyle(color: AppTheme.accent, fontSize: 12))
          else if (state.status == VerificationStatus.pending)
            Text(l.verificationPendingBody,
                style: const TextStyle(color: AppTheme.warning, fontSize: 12))
          else
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: (state.canSubmit && !_submitting) ? _submit : null,
                child: _submitting
                    ? const SizedBox(
                        height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                    : Text(l.verificationSubmit),
              ),
            ),
        ],
      ),
    );
  }
}

class _DocumentRow extends StatelessWidget {
  const _DocumentRow({
    required this.label,
    required this.uploaded,
    required this.busy,
    required this.enabled,
    required this.onTap,
  });

  final String label;
  final bool uploaded;
  final bool busy;
  final bool enabled;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);

    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        children: [
          Icon(
            uploaded ? Icons.check_circle : Icons.radio_button_unchecked,
            size: 18,
            color: uploaded ? AppTheme.accent : AppTheme.muted,
          ),
          const SizedBox(width: 10),
          Expanded(child: Text(label, style: const TextStyle(fontSize: 13))),
          if (busy)
            const SizedBox(
              height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2))
          else
            TextButton(
              onPressed: enabled ? onTap : null,
              child: Text(uploaded ? l.docReplace : l.docUpload),
            ),
        ],
      ),
    );
  }
}
