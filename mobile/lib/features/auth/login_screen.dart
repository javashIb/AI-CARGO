import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/data/repositories.dart';
import '../../core/network/api_exception.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';

/// Phone sign-in, in two steps.
///
/// The code is delivered by the Telegram Gateway, so a number with no Telegram
/// account cannot receive it. The server checks that *before* issuing a code
/// and answers TELEGRAM_UNREACHABLE; this screen shows that as a specific
/// instruction rather than a generic failure, because "your number is wrong"
/// and "install Telegram" are different problems with different fixes.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _phoneController = TextEditingController(text: '+998 ');
  final _codeController = TextEditingController();

  OtpChallenge? _challenge;
  bool _busy = false;
  String? _error;
  int _resendIn = 0;
  Timer? _timer;

  @override
  void dispose() {
    _timer?.cancel();
    _phoneController.dispose();
    _codeController.dispose();
    super.dispose();
  }

  String get _digits => _phoneController.text.replaceAll(RegExp(r'\D'), '');

  Future<void> _sendCode() async {
    final l = L.of(context);
    if (_digits.length < 12) {
      setState(() => _error = l.loginInvalidPhone);
      return;
    }

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      final challenge =
          await ref.read(authRepositoryProvider).requestCode('+$_digits');
      if (!mounted) return;
      setState(() {
        _challenge = challenge;
        // Demo mode returns the code in the body so the product can be shown
        // on stage without a handset. It is never returned in production.
        if (challenge.demoCode != null) _codeController.text = challenge.demoCode!;
      });
      _startResendCountdown(challenge.expiresIn);
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() => _error = error.localized(context));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _startResendCountdown(int seconds) {
    _timer?.cancel();
    setState(() => _resendIn = seconds);
    _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted || _resendIn <= 1) {
        timer.cancel();
        if (mounted) setState(() => _resendIn = 0);
        return;
      }
      setState(() => _resendIn--);
    });
  }

  Future<void> _verify() async {
    final l = L.of(context);
    final code = _codeController.text.trim();
    if (code.length != 6) {
      setState(() => _error = l.loginInvalidCode);
      return;
    }

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      // Without this the account is created with the server's default role and
      // a driver who chose "Driver" lands on the shipper dashboard, unable to
      // register a vehicle at all.
      final preferred = await ref.read(tokenStoreProvider).readPreferredRole();
      final user = await ref
          .read(authRepositoryProvider)
          .verifyCode('+$_digits', code, role: preferred);
      if (!mounted) return;
      ref.read(authProvider.notifier).signedIn(user);
      context.go('/home');
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() => _error = error.localized(context));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final onCodeStep = _challenge != null;

    return Scaffold(
      appBar: AppBar(
        leading: onCodeStep
            ? IconButton(
                icon: const Icon(Icons.arrow_back),
                onPressed: () => setState(() {
                  _challenge = null;
                  _error = null;
                }),
              )
            : null,
        title: Text(onCodeStep ? l.loginCodeTitle : l.loginTitle),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (!onCodeStep) ..._phoneStep(l) else ..._codeStep(l),
              if (_error != null) ...[
                const SizedBox(height: 16),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppTheme.danger.withValues(alpha: 0.10),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppTheme.danger.withValues(alpha: 0.4)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.error_outline, color: AppTheme.danger, size: 18),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(_error!,
                            style: const TextStyle(color: AppTheme.danger, fontSize: 13)),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 24),
              FilledButton(
                onPressed: _busy ? null : (onCodeStep ? _verify : _sendCode),
                child: _busy
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(onCodeStep ? l.loginVerify : l.loginSendCode),
              ),
              if (!onCodeStep) ...[
                const SizedBox(height: 12),
                TextButton(
                  onPressed: () {
                    ref.read(authProvider.notifier).continueAsGuest();
                    context.go('/home');
                  },
                  child: Text(l.roleGuest),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  List<Widget> _phoneStep(L l) => [
        const SizedBox(height: 16),
        Text(l.loginPhoneLabel,
            style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
        const SizedBox(height: 8),
        TextField(
          controller: _phoneController,
          keyboardType: TextInputType.phone,
          autofocus: true,
          style: const TextStyle(fontSize: 18, letterSpacing: 1),
          inputFormatters: [
            FilteringTextInputFormatter.allow(RegExp(r'[0-9+ ]')),
            // "+998 " plus nine digits. Twenty let a user type sixteen digits
            // and then be told to "enter the full phone number".
            LengthLimitingTextInputFormatter(14),
          ],
          decoration: InputDecoration(hintText: l.loginPhoneHint),
          onChanged: (_) => setState(() => _error = null),
          onSubmitted: (_) => _sendCode(),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            const Icon(Icons.telegram, size: 16, color: AppTheme.route),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                // Not loginCodeSentVia: that one names the number the code went
                // to, and passing the literal "Telegram" as the phone rendered
                // as "Code sent via Telegram to Telegram".
                l.loginTelegramHint,
                style: const TextStyle(color: AppTheme.muted, fontSize: 12),
              ),
            ),
          ],
        ),
      ];

  List<Widget> _codeStep(L l) => [
        const SizedBox(height: 16),
        Text(
          l.loginCodeSentVia('+$_digits'),
          style: const TextStyle(color: AppTheme.muted, fontSize: 13),
        ),
        const SizedBox(height: 16),
        TextField(
          controller: _codeController,
          keyboardType: TextInputType.number,
          autofocus: true,
          textAlign: TextAlign.center,
          maxLength: 6,
          style: const TextStyle(fontSize: 30, letterSpacing: 14, fontWeight: FontWeight.w600),
          inputFormatters: [FilteringTextInputFormatter.digitsOnly],
          decoration: InputDecoration(
            counterText: '',
            hintText: '••••••',
            labelText: l.loginCodeLabel,
          ),
          onChanged: (value) {
            setState(() => _error = null);
            if (value.length == 6) _verify();
          },
        ),
        if (_challenge?.demoMode == true) ...[
          const SizedBox(height: 8),
          Text(
            l.loginDemoHint,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppTheme.warning, fontSize: 12),
          ),
        ],
        const SizedBox(height: 16),
        Center(
          child: _resendIn > 0
              ? Text(
                  l.loginResendIn(_resendIn),
                  style: const TextStyle(color: AppTheme.muted, fontSize: 13),
                )
              : TextButton(onPressed: _busy ? null : _sendCode, child: Text(l.loginResend)),
        ),
      ];
}
