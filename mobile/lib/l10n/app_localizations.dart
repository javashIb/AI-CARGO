import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_ru.dart';
import 'app_localizations_uz.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of L
/// returned by `L.of(context)`.
///
/// Applications need to include `L.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: L.localizationsDelegates,
///   supportedLocales: L.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the L.supportedLocales
/// property.
abstract class L {
  L(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static L of(BuildContext context) {
    return Localizations.of<L>(context, L)!;
  }

  static const LocalizationsDelegate<L> delegate = _LDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ru'),
    Locale('uz'),
  ];

  /// No description provided for @appName.
  ///
  /// In uz, this message translates to:
  /// **'AI-CARGO'**
  String get appName;

  /// No description provided for @tagline.
  ///
  /// In uz, this message translates to:
  /// **'O\'zbekiston yuk mashinalari 40% masofani bo\'sh bosib o\'tadi. Biz buni AI bilan hal qilamiz.'**
  String get tagline;

  /// No description provided for @actionContinue.
  ///
  /// In uz, this message translates to:
  /// **'Davom etish'**
  String get actionContinue;

  /// No description provided for @actionCancel.
  ///
  /// In uz, this message translates to:
  /// **'Bekor qilish'**
  String get actionCancel;

  /// No description provided for @actionSave.
  ///
  /// In uz, this message translates to:
  /// **'Saqlash'**
  String get actionSave;

  /// No description provided for @actionRetry.
  ///
  /// In uz, this message translates to:
  /// **'Qayta urinish'**
  String get actionRetry;

  /// No description provided for @actionSubmit.
  ///
  /// In uz, this message translates to:
  /// **'Yuborish'**
  String get actionSubmit;

  /// No description provided for @actionDelete.
  ///
  /// In uz, this message translates to:
  /// **'O\'chirish'**
  String get actionDelete;

  /// No description provided for @actionClose.
  ///
  /// In uz, this message translates to:
  /// **'Yopish'**
  String get actionClose;

  /// No description provided for @actionApply.
  ///
  /// In uz, this message translates to:
  /// **'Qo\'llash'**
  String get actionApply;

  /// No description provided for @actionReset.
  ///
  /// In uz, this message translates to:
  /// **'Tozalash'**
  String get actionReset;

  /// No description provided for @actionSignIn.
  ///
  /// In uz, this message translates to:
  /// **'Kirish'**
  String get actionSignIn;

  /// No description provided for @actionSignOut.
  ///
  /// In uz, this message translates to:
  /// **'Chiqish'**
  String get actionSignOut;

  /// No description provided for @actionSkip.
  ///
  /// In uz, this message translates to:
  /// **'O\'tkazib yuborish'**
  String get actionSkip;

  /// No description provided for @loading.
  ///
  /// In uz, this message translates to:
  /// **'Yuklanmoqda…'**
  String get loading;

  /// No description provided for @errorGeneric.
  ///
  /// In uz, this message translates to:
  /// **'Xatolik yuz berdi'**
  String get errorGeneric;

  /// No description provided for @errorNetwork.
  ///
  /// In uz, this message translates to:
  /// **'Internet aloqasi yo\'q. Ulanishni tekshiring.'**
  String get errorNetwork;

  /// No description provided for @errorTimeout.
  ///
  /// In uz, this message translates to:
  /// **'Server javob bermadi. Qayta urinib ko\'ring.'**
  String get errorTimeout;

  /// No description provided for @errorServer.
  ///
  /// In uz, this message translates to:
  /// **'Serverda xatolik. Birozdan so\'ng urinib ko\'ring.'**
  String get errorServer;

  /// No description provided for @errorNotFound.
  ///
  /// In uz, this message translates to:
  /// **'Topilmadi'**
  String get errorNotFound;

  /// No description provided for @errorNotYours.
  ///
  /// In uz, this message translates to:
  /// **'Bu sizga tegishli emas'**
  String get errorNotYours;

  /// No description provided for @errorForbidden.
  ///
  /// In uz, this message translates to:
  /// **'Bunga ruxsatingiz yo\'q'**
  String get errorForbidden;

  /// No description provided for @errorSessionExpired.
  ///
  /// In uz, this message translates to:
  /// **'Seans tugadi. Qaytadan kiring.'**
  String get errorSessionExpired;

  /// No description provided for @errorAccountInactive.
  ///
  /// In uz, this message translates to:
  /// **'Hisob bloklangan'**
  String get errorAccountInactive;

  /// No description provided for @errorOtpInvalid.
  ///
  /// In uz, this message translates to:
  /// **'Kod noto\'g\'ri'**
  String get errorOtpInvalid;

  /// No description provided for @errorOtpExpired.
  ///
  /// In uz, this message translates to:
  /// **'Kod muddati tugagan. Yangisini so\'rang.'**
  String get errorOtpExpired;

  /// No description provided for @errorOtpAttempts.
  ///
  /// In uz, this message translates to:
  /// **'Urinishlar tugadi. Yangi kod so\'rang.'**
  String get errorOtpAttempts;

  /// No description provided for @errorOtpRateLimited.
  ///
  /// In uz, this message translates to:
  /// **'Juda ko\'p so\'rov. Birozdan keyin urinib ko\'ring.'**
  String get errorOtpRateLimited;

  /// No description provided for @errorLoadNotOpen.
  ///
  /// In uz, this message translates to:
  /// **'Bu yuk endi takliflar qabul qilmaydi'**
  String get errorLoadNotOpen;

  /// No description provided for @errorBidNotPending.
  ///
  /// In uz, this message translates to:
  /// **'Bu taklif allaqachon ko\'rib chiqilgan'**
  String get errorBidNotPending;

  /// No description provided for @errorTripTransition.
  ///
  /// In uz, this message translates to:
  /// **'Reys holatini bunday o\'zgartirib bo\'lmaydi'**
  String get errorTripTransition;

  /// No description provided for @errorDocumentsIncomplete.
  ///
  /// In uz, this message translates to:
  /// **'Avval barcha hujjatlarni yuklang'**
  String get errorDocumentsIncomplete;

  /// No description provided for @errorAlreadySubmitted.
  ///
  /// In uz, this message translates to:
  /// **'Allaqachon ko\'rib chiqilmoqda'**
  String get errorAlreadySubmitted;

  /// No description provided for @errorDocumentLocked.
  ///
  /// In uz, this message translates to:
  /// **'Ko\'rib chiqish davomida hujjatlarni o\'zgartirib bo\'lmaydi'**
  String get errorDocumentLocked;

  /// No description provided for @errorReasonRequired.
  ///
  /// In uz, this message translates to:
  /// **'Sabab ko\'rsatilishi shart'**
  String get errorReasonRequired;

  /// No description provided for @errorBudgetRange.
  ///
  /// In uz, this message translates to:
  /// **'Maksimal byudjet minimaldan kam bo\'lmasligi kerak'**
  String get errorBudgetRange;

  /// No description provided for @errorCapacityExceeds.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh sig\'im transport sig\'imidan oshib ketdi'**
  String get errorCapacityExceeds;

  /// No description provided for @errorWindowInPast.
  ///
  /// In uz, this message translates to:
  /// **'Sana kelajakda bo\'lishi kerak'**
  String get errorWindowInPast;

  /// No description provided for @errorFxMissing.
  ///
  /// In uz, this message translates to:
  /// **'Valyuta kursi mavjud emas. Keyinroq urinib ko\'ring.'**
  String get errorFxMissing;

  /// No description provided for @errorStorageUnavailable.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash hozircha ishlamaydi. Keyinroq urinib ko\'ring.'**
  String get errorStorageUnavailable;

  /// No description provided for @validationRequired.
  ///
  /// In uz, this message translates to:
  /// **'To\'ldirilishi shart'**
  String get validationRequired;

  /// No description provided for @validationPositive.
  ///
  /// In uz, this message translates to:
  /// **'Noldan katta son kiriting'**
  String get validationPositive;

  /// No description provided for @validationYear.
  ///
  /// In uz, this message translates to:
  /// **'Yil 1950 va 2100 orasida bo\'lishi kerak'**
  String get validationYear;

  /// No description provided for @matchTitle.
  ///
  /// In uz, this message translates to:
  /// **'AI mos transportlar'**
  String get matchTitle;

  /// No description provided for @matchFind.
  ///
  /// In uz, this message translates to:
  /// **'AI orqali mos transport topish'**
  String get matchFind;

  /// No description provided for @matchEmpty.
  ///
  /// In uz, this message translates to:
  /// **'Mos transport topilmadi'**
  String get matchEmpty;

  /// No description provided for @matchStats.
  ///
  /// In uz, this message translates to:
  /// **'{count} ta transport {ms} ms ichida ko\'rib chiqildi'**
  String matchStats(int count, int ms);

  /// No description provided for @matchScore.
  ///
  /// In uz, this message translates to:
  /// **'Moslik'**
  String get matchScore;

  /// No description provided for @matchDeadhead.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh yo\'l'**
  String get matchDeadhead;

  /// No description provided for @matchTotalKm.
  ///
  /// In uz, this message translates to:
  /// **'Jami masofa'**
  String get matchTotalKm;

  /// No description provided for @matchSuggested.
  ///
  /// In uz, this message translates to:
  /// **'Tavsiya etilgan narx'**
  String get matchSuggested;

  /// No description provided for @matchBreakdown.
  ///
  /// In uz, this message translates to:
  /// **'Baho tarkibi'**
  String get matchBreakdown;

  /// No description provided for @matchBackhaul.
  ///
  /// In uz, this message translates to:
  /// **'Qaytish reysi'**
  String get matchBackhaul;

  /// No description provided for @reasonBackhaulEliminates.
  ///
  /// In uz, this message translates to:
  /// **'{km} km bo\'sh yo\'lni yo\'q qiladi'**
  String reasonBackhaulEliminates(String km);

  /// No description provided for @reasonReturningEmpty.
  ///
  /// In uz, this message translates to:
  /// **'Allaqachon bo\'sh qaytmoqda'**
  String get reasonReturningEmpty;

  /// No description provided for @reasonNearby.
  ///
  /// In uz, this message translates to:
  /// **'Olish nuqtasidan {km} km'**
  String reasonNearby(String km);

  /// No description provided for @reasonWithinBudget.
  ///
  /// In uz, this message translates to:
  /// **'Byudjet ichida'**
  String get reasonWithinBudget;

  /// No description provided for @reasonUnderBudget.
  ///
  /// In uz, this message translates to:
  /// **'Byudjetdan {pct}% arzon'**
  String reasonUnderBudget(String pct);

  /// No description provided for @reasonTopRated.
  ///
  /// In uz, this message translates to:
  /// **'Yuqori reytingli tashuvchi'**
  String get reasonTopRated;

  /// No description provided for @reasonUtilization.
  ///
  /// In uz, this message translates to:
  /// **'{pct}% to\'ldiriladi'**
  String reasonUtilization(String pct);

  /// No description provided for @reasonExperienced.
  ///
  /// In uz, this message translates to:
  /// **'Bu yuk turida tajribali'**
  String get reasonExperienced;

  /// No description provided for @reasonArrivesEarly.
  ///
  /// In uz, this message translates to:
  /// **'{h} soat oldin yetib boradi'**
  String reasonArrivesEarly(String h);

  /// No description provided for @reasonMeetsAll.
  ///
  /// In uz, this message translates to:
  /// **'Barcha talablarga javob beradi'**
  String get reasonMeetsAll;

  /// No description provided for @scoreProximity.
  ///
  /// In uz, this message translates to:
  /// **'Yaqinlik'**
  String get scoreProximity;

  /// No description provided for @scoreBackhaul.
  ///
  /// In uz, this message translates to:
  /// **'Qaytish reysi'**
  String get scoreBackhaul;

  /// No description provided for @scorePriceFit.
  ///
  /// In uz, this message translates to:
  /// **'Narx mosligi'**
  String get scorePriceFit;

  /// No description provided for @scoreReliability.
  ///
  /// In uz, this message translates to:
  /// **'Ishonchlilik'**
  String get scoreReliability;

  /// No description provided for @scoreCapacityFit.
  ///
  /// In uz, this message translates to:
  /// **'Sig\'im mosligi'**
  String get scoreCapacityFit;

  /// No description provided for @scoreCargoAffinity.
  ///
  /// In uz, this message translates to:
  /// **'Yuk tajribasi'**
  String get scoreCargoAffinity;

  /// No description provided for @emptyGeneric.
  ///
  /// In uz, this message translates to:
  /// **'Hozircha ma\'lumot yo\'q'**
  String get emptyGeneric;

  /// No description provided for @onboardingTitle.
  ///
  /// In uz, this message translates to:
  /// **'Xush kelibsiz'**
  String get onboardingTitle;

  /// No description provided for @onboardingSubtitle.
  ///
  /// In uz, this message translates to:
  /// **'Yuk va transportni AI yordamida bog\'laymiz'**
  String get onboardingSubtitle;

  /// No description provided for @introFindWork.
  ///
  /// In uz, this message translates to:
  /// **'Yo\'nalishingizdagi yuklarni toping'**
  String get introFindWork;

  /// No description provided for @introBackhaul.
  ///
  /// In uz, this message translates to:
  /// **'Qaytish yo\'lini bo\'sh bosib o\'tmang'**
  String get introBackhaul;

  /// No description provided for @introVerified.
  ///
  /// In uz, this message translates to:
  /// **'Barcha haydovchilar hujjatlari tekshiriladi'**
  String get introVerified;

  /// No description provided for @chooseLanguage.
  ///
  /// In uz, this message translates to:
  /// **'Tilni tanlang'**
  String get chooseLanguage;

  /// No description provided for @chooseRole.
  ///
  /// In uz, this message translates to:
  /// **'Siz kimsiz?'**
  String get chooseRole;

  /// No description provided for @roleDriver.
  ///
  /// In uz, this message translates to:
  /// **'Haydovchi'**
  String get roleDriver;

  /// No description provided for @roleDriverHint.
  ///
  /// In uz, this message translates to:
  /// **'Yuk tashiyman'**
  String get roleDriverHint;

  /// No description provided for @roleShipper.
  ///
  /// In uz, this message translates to:
  /// **'Yuk egasi'**
  String get roleShipper;

  /// No description provided for @roleShipperHint.
  ///
  /// In uz, this message translates to:
  /// **'Yuk jo\'nataman'**
  String get roleShipperHint;

  /// No description provided for @roleLogistician.
  ///
  /// In uz, this message translates to:
  /// **'Logist'**
  String get roleLogistician;

  /// No description provided for @roleLogisticianHint.
  ///
  /// In uz, this message translates to:
  /// **'Yuk va transportni bog\'layman'**
  String get roleLogisticianHint;

  /// No description provided for @roleGuest.
  ///
  /// In uz, this message translates to:
  /// **'Mehmon sifatida ko\'rish'**
  String get roleGuest;

  /// No description provided for @roleGuestHint.
  ///
  /// In uz, this message translates to:
  /// **'Ro\'yxatdan o\'tmasdan ko\'rish'**
  String get roleGuestHint;

  /// No description provided for @loginTitle.
  ///
  /// In uz, this message translates to:
  /// **'Kirish'**
  String get loginTitle;

  /// No description provided for @loginPhoneLabel.
  ///
  /// In uz, this message translates to:
  /// **'Telefon raqami'**
  String get loginPhoneLabel;

  /// No description provided for @loginPhoneHint.
  ///
  /// In uz, this message translates to:
  /// **'+998 90 123 45 67'**
  String get loginPhoneHint;

  /// No description provided for @loginSendCode.
  ///
  /// In uz, this message translates to:
  /// **'Kod yuborish'**
  String get loginSendCode;

  /// No description provided for @loginCodeTitle.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlash kodi'**
  String get loginCodeTitle;

  /// No description provided for @loginCodeSentVia.
  ///
  /// In uz, this message translates to:
  /// **'Kod Telegram orqali {phone} raqamiga yuborildi'**
  String loginCodeSentVia(String phone);

  /// No description provided for @loginTelegramHint.
  ///
  /// In uz, this message translates to:
  /// **'Kod Telegram ilovasiga yuboriladi'**
  String get loginTelegramHint;

  /// No description provided for @loginCodeLabel.
  ///
  /// In uz, this message translates to:
  /// **'6 xonali kod'**
  String get loginCodeLabel;

  /// No description provided for @loginVerify.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlash'**
  String get loginVerify;

  /// No description provided for @loginResendIn.
  ///
  /// In uz, this message translates to:
  /// **'Qayta yuborish {seconds} soniyadan keyin'**
  String loginResendIn(int seconds);

  /// No description provided for @loginResend.
  ///
  /// In uz, this message translates to:
  /// **'Kodni qayta yuborish'**
  String get loginResend;

  /// No description provided for @loginNoTelegram.
  ///
  /// In uz, this message translates to:
  /// **'Bu raqamda Telegram yo\'q. Telegram o\'rnatilgan raqamdan foydalaning.'**
  String get loginNoTelegram;

  /// No description provided for @loginDemoHint.
  ///
  /// In uz, this message translates to:
  /// **'Demo rejim: kod 000000'**
  String get loginDemoHint;

  /// No description provided for @loginInvalidPhone.
  ///
  /// In uz, this message translates to:
  /// **'Telefon raqamini to\'liq kiriting'**
  String get loginInvalidPhone;

  /// No description provided for @loginInvalidCode.
  ///
  /// In uz, this message translates to:
  /// **'Kod 6 ta raqamdan iborat bo\'lishi kerak'**
  String get loginInvalidCode;

  /// No description provided for @navHome.
  ///
  /// In uz, this message translates to:
  /// **'Bosh sahifa'**
  String get navHome;

  /// No description provided for @navSearch.
  ///
  /// In uz, this message translates to:
  /// **'Qidiruv'**
  String get navSearch;

  /// No description provided for @navCargo.
  ///
  /// In uz, this message translates to:
  /// **'Yuklar'**
  String get navCargo;

  /// No description provided for @navTrucks.
  ///
  /// In uz, this message translates to:
  /// **'Transport'**
  String get navTrucks;

  /// No description provided for @navMyLoads.
  ///
  /// In uz, this message translates to:
  /// **'Mening yuklarim'**
  String get navMyLoads;

  /// No description provided for @navTrips.
  ///
  /// In uz, this message translates to:
  /// **'Reyslar'**
  String get navTrips;

  /// No description provided for @navMap.
  ///
  /// In uz, this message translates to:
  /// **'Xarita'**
  String get navMap;

  /// No description provided for @navNotifications.
  ///
  /// In uz, this message translates to:
  /// **'Bildirishnomalar'**
  String get navNotifications;

  /// No description provided for @navAlerts.
  ///
  /// In uz, this message translates to:
  /// **'Xabarlar'**
  String get navAlerts;

  /// No description provided for @navProfile.
  ///
  /// In uz, this message translates to:
  /// **'Profil'**
  String get navProfile;

  /// No description provided for @guestBannerTitle.
  ///
  /// In uz, this message translates to:
  /// **'Siz mehmon rejimidasiz'**
  String get guestBannerTitle;

  /// No description provided for @guestBannerBody.
  ///
  /// In uz, this message translates to:
  /// **'Ariza topshirish va yuk joylash uchun ro\'yxatdan o\'ting'**
  String get guestBannerBody;

  /// No description provided for @guestSignUp.
  ///
  /// In uz, this message translates to:
  /// **'Ro\'yxatdan o\'tish'**
  String get guestSignUp;

  /// No description provided for @driverHomeTitle.
  ///
  /// In uz, this message translates to:
  /// **'Ish topish'**
  String get driverHomeTitle;

  /// No description provided for @driverStatsTrips.
  ///
  /// In uz, this message translates to:
  /// **'Reyslar'**
  String get driverStatsTrips;

  /// No description provided for @driverStatsRating.
  ///
  /// In uz, this message translates to:
  /// **'Reyting'**
  String get driverStatsRating;

  /// No description provided for @driverStatsEarned.
  ///
  /// In uz, this message translates to:
  /// **'Daromad'**
  String get driverStatsEarned;

  /// No description provided for @driverNoVehicle.
  ///
  /// In uz, this message translates to:
  /// **'Avval transportingizni ro\'yxatdan o\'tkazing'**
  String get driverNoVehicle;

  /// No description provided for @driverAddVehicle.
  ///
  /// In uz, this message translates to:
  /// **'Transport qo\'shish'**
  String get driverAddVehicle;

  /// No description provided for @shipperHomeTitle.
  ///
  /// In uz, this message translates to:
  /// **'Mening yuklarim'**
  String get shipperHomeTitle;

  /// No description provided for @shipperPostLoad.
  ///
  /// In uz, this message translates to:
  /// **'Yuk joylash'**
  String get shipperPostLoad;

  /// No description provided for @shipperStatsOpen.
  ///
  /// In uz, this message translates to:
  /// **'Ochiq'**
  String get shipperStatsOpen;

  /// No description provided for @shipperStatsInTransit.
  ///
  /// In uz, this message translates to:
  /// **'Yo\'lda'**
  String get shipperStatsInTransit;

  /// No description provided for @shipperStatsDelivered.
  ///
  /// In uz, this message translates to:
  /// **'Yetkazilgan'**
  String get shipperStatsDelivered;

  /// No description provided for @logisticianHomeTitle.
  ///
  /// In uz, this message translates to:
  /// **'Bozor'**
  String get logisticianHomeTitle;

  /// No description provided for @logisticianOpenLoads.
  ///
  /// In uz, this message translates to:
  /// **'Ochiq yuklar'**
  String get logisticianOpenLoads;

  /// No description provided for @logisticianAvailableTrucks.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh transportlar'**
  String get logisticianAvailableTrucks;

  /// No description provided for @logisticianEmptyKmSaved.
  ///
  /// In uz, this message translates to:
  /// **'Tejalgan bo\'sh km'**
  String get logisticianEmptyKmSaved;

  /// No description provided for @verificationTitle.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlash'**
  String get verificationTitle;

  /// No description provided for @verificationStatusDraft.
  ///
  /// In uz, this message translates to:
  /// **'Yuborilmagan'**
  String get verificationStatusDraft;

  /// No description provided for @verificationStatusPending.
  ///
  /// In uz, this message translates to:
  /// **'Tekshirilmoqda'**
  String get verificationStatusPending;

  /// No description provided for @verificationStatusApproved.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlangan'**
  String get verificationStatusApproved;

  /// No description provided for @verificationStatusRejected.
  ///
  /// In uz, this message translates to:
  /// **'Rad etilgan'**
  String get verificationStatusRejected;

  /// No description provided for @verificationStatusSuspended.
  ///
  /// In uz, this message translates to:
  /// **'To\'xtatilgan'**
  String get verificationStatusSuspended;

  /// No description provided for @verificationPendingBody.
  ///
  /// In uz, this message translates to:
  /// **'Hujjatlaringiz tekshirilmoqda. Odatda 1 ish kuni davom etadi.'**
  String get verificationPendingBody;

  /// No description provided for @verificationApprovedBody.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlandingiz. Endi buyurtmalarga ariza topshirishingiz mumkin.'**
  String get verificationApprovedBody;

  /// No description provided for @verificationRejectedBody.
  ///
  /// In uz, this message translates to:
  /// **'Rad etish sababi: {reason}'**
  String verificationRejectedBody(String reason);

  /// No description provided for @verificationSubmit.
  ///
  /// In uz, this message translates to:
  /// **'Tekshiruvga yuborish'**
  String get verificationSubmit;

  /// No description provided for @verificationDocumentsProgress.
  ///
  /// In uz, this message translates to:
  /// **'{uploaded} / {total} hujjat yuklandi'**
  String verificationDocumentsProgress(int uploaded, int total);

  /// No description provided for @verificationMissing.
  ///
  /// In uz, this message translates to:
  /// **'Yuklanmagan hujjatlar'**
  String get verificationMissing;

  /// No description provided for @docVehiclePhoto.
  ///
  /// In uz, this message translates to:
  /// **'Transport surati'**
  String get docVehiclePhoto;

  /// No description provided for @docTechPassportFront.
  ///
  /// In uz, this message translates to:
  /// **'Tex passport (old tomon)'**
  String get docTechPassportFront;

  /// No description provided for @docTechPassportBack.
  ///
  /// In uz, this message translates to:
  /// **'Tex passport (orqa tomon)'**
  String get docTechPassportBack;

  /// No description provided for @docDriverLicense.
  ///
  /// In uz, this message translates to:
  /// **'Haydovchilik guvohnomasi'**
  String get docDriverLicense;

  /// No description provided for @docOther.
  ///
  /// In uz, this message translates to:
  /// **'Boshqa hujjat'**
  String get docOther;

  /// No description provided for @docUpload.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash'**
  String get docUpload;

  /// No description provided for @docReplace.
  ///
  /// In uz, this message translates to:
  /// **'Almashtirish'**
  String get docReplace;

  /// No description provided for @docTakePhoto.
  ///
  /// In uz, this message translates to:
  /// **'Suratga olish'**
  String get docTakePhoto;

  /// No description provided for @docFromGallery.
  ///
  /// In uz, this message translates to:
  /// **'Galereyadan tanlash'**
  String get docFromGallery;

  /// No description provided for @docUploading.
  ///
  /// In uz, this message translates to:
  /// **'Yuklanmoqda…'**
  String get docUploading;

  /// No description provided for @docTooLarge.
  ///
  /// In uz, this message translates to:
  /// **'Fayl juda katta'**
  String get docTooLarge;

  /// No description provided for @vehicleTitle.
  ///
  /// In uz, this message translates to:
  /// **'Transport'**
  String get vehicleTitle;

  /// No description provided for @vehicleAdd.
  ///
  /// In uz, this message translates to:
  /// **'Transport qo\'shish'**
  String get vehicleAdd;

  /// No description provided for @vehiclePlate.
  ///
  /// In uz, this message translates to:
  /// **'Davlat raqami'**
  String get vehiclePlate;

  /// No description provided for @vehiclePlateHint.
  ///
  /// In uz, this message translates to:
  /// **'01 A 777 BC'**
  String get vehiclePlateHint;

  /// No description provided for @vehicleMake.
  ///
  /// In uz, this message translates to:
  /// **'Ishlab chiqaruvchi'**
  String get vehicleMake;

  /// No description provided for @vehicleModel.
  ///
  /// In uz, this message translates to:
  /// **'Model'**
  String get vehicleModel;

  /// No description provided for @vehicleYear.
  ///
  /// In uz, this message translates to:
  /// **'Ishlab chiqarilgan yili'**
  String get vehicleYear;

  /// No description provided for @vehicleType.
  ///
  /// In uz, this message translates to:
  /// **'Kuzov turi'**
  String get vehicleType;

  /// No description provided for @vehicleCapacity.
  ///
  /// In uz, this message translates to:
  /// **'Yuk ko\'tarish (kg)'**
  String get vehicleCapacity;

  /// No description provided for @vehicleVolume.
  ///
  /// In uz, this message translates to:
  /// **'Hajm (m³)'**
  String get vehicleVolume;

  /// No description provided for @vehicleHasTrailer.
  ///
  /// In uz, this message translates to:
  /// **'Tirkama bor'**
  String get vehicleHasTrailer;

  /// No description provided for @vehicleTrailerType.
  ///
  /// In uz, this message translates to:
  /// **'Tirkama turi'**
  String get vehicleTrailerType;

  /// No description provided for @vehicleHomeBase.
  ///
  /// In uz, this message translates to:
  /// **'Doimiy joylashuv'**
  String get vehicleHomeBase;

  /// No description provided for @vehicleHomeBaseHint.
  ///
  /// In uz, this message translates to:
  /// **'Bu yerdan qaytish reyslari sizga birinchi bo\'lib taklif qilinadi'**
  String get vehicleHomeBaseHint;

  /// No description provided for @vehicleCostPerKm.
  ///
  /// In uz, this message translates to:
  /// **'1 km narxi'**
  String get vehicleCostPerKm;

  /// No description provided for @vehicleSaved.
  ///
  /// In uz, this message translates to:
  /// **'Transport saqlandi'**
  String get vehicleSaved;

  /// No description provided for @vTypeTENT.
  ///
  /// In uz, this message translates to:
  /// **'Tent'**
  String get vTypeTENT;

  /// No description provided for @vTypeREEFER.
  ///
  /// In uz, this message translates to:
  /// **'Refrijerator'**
  String get vTypeREEFER;

  /// No description provided for @vTypeFLATBED.
  ///
  /// In uz, this message translates to:
  /// **'Ochiq platforma'**
  String get vTypeFLATBED;

  /// No description provided for @vTypeTANKER.
  ///
  /// In uz, this message translates to:
  /// **'Sisterna'**
  String get vTypeTANKER;

  /// No description provided for @vTypeCONTAINER.
  ///
  /// In uz, this message translates to:
  /// **'Konteyner'**
  String get vTypeCONTAINER;

  /// No description provided for @vTypeDUMP.
  ///
  /// In uz, this message translates to:
  /// **'Samosval'**
  String get vTypeDUMP;

  /// No description provided for @vTypeBOX.
  ///
  /// In uz, this message translates to:
  /// **'Yopiq kuzov'**
  String get vTypeBOX;

  /// No description provided for @vTypeLOWBOY.
  ///
  /// In uz, this message translates to:
  /// **'Tral'**
  String get vTypeLOWBOY;

  /// No description provided for @vTypeISOTHERMAL.
  ///
  /// In uz, this message translates to:
  /// **'Izotermik'**
  String get vTypeISOTHERMAL;

  /// No description provided for @vTypeVAN.
  ///
  /// In uz, this message translates to:
  /// **'Furgon'**
  String get vTypeVAN;

  /// No description provided for @vTypePLATFORM.
  ///
  /// In uz, this message translates to:
  /// **'Platforma'**
  String get vTypePLATFORM;

  /// No description provided for @vTypeOTHER.
  ///
  /// In uz, this message translates to:
  /// **'Boshqa'**
  String get vTypeOTHER;

  /// No description provided for @loadsTitle.
  ///
  /// In uz, this message translates to:
  /// **'Yuklar'**
  String get loadsTitle;

  /// No description provided for @loadPost.
  ///
  /// In uz, this message translates to:
  /// **'Yuk joylash'**
  String get loadPost;

  /// No description provided for @loadTitleLabel.
  ///
  /// In uz, this message translates to:
  /// **'Yuk nomi'**
  String get loadTitleLabel;

  /// No description provided for @loadWeight.
  ///
  /// In uz, this message translates to:
  /// **'Og\'irligi (kg)'**
  String get loadWeight;

  /// No description provided for @loadVolume.
  ///
  /// In uz, this message translates to:
  /// **'Hajmi (m³)'**
  String get loadVolume;

  /// No description provided for @loadPickupCity.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash shahri'**
  String get loadPickupCity;

  /// No description provided for @loadDropoffCity.
  ///
  /// In uz, this message translates to:
  /// **'Tushirish shahri'**
  String get loadDropoffCity;

  /// No description provided for @loadPickupAddress.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash manzili'**
  String get loadPickupAddress;

  /// No description provided for @loadDropoffAddress.
  ///
  /// In uz, this message translates to:
  /// **'Tushirish manzili'**
  String get loadDropoffAddress;

  /// No description provided for @loadPickupFrom.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash boshlanishi'**
  String get loadPickupFrom;

  /// No description provided for @loadPickupUntil.
  ///
  /// In uz, this message translates to:
  /// **'Yuklash tugashi'**
  String get loadPickupUntil;

  /// No description provided for @loadDeliverBy.
  ///
  /// In uz, this message translates to:
  /// **'Yetkazish muddati'**
  String get loadDeliverBy;

  /// No description provided for @loadBudget.
  ///
  /// In uz, this message translates to:
  /// **'Byudjet'**
  String get loadBudget;

  /// No description provided for @loadBudgetMin.
  ///
  /// In uz, this message translates to:
  /// **'Eng kam'**
  String get loadBudgetMin;

  /// No description provided for @loadBudgetMax.
  ///
  /// In uz, this message translates to:
  /// **'Eng ko\'p'**
  String get loadBudgetMax;

  /// No description provided for @loadCargoType.
  ///
  /// In uz, this message translates to:
  /// **'Yuk turi'**
  String get loadCargoType;

  /// No description provided for @payCash.
  ///
  /// In uz, this message translates to:
  /// **'Naqd pul'**
  String get payCash;

  /// No description provided for @payTransfer.
  ///
  /// In uz, this message translates to:
  /// **'Pul o\'tkazma'**
  String get payTransfer;

  /// No description provided for @payCard.
  ///
  /// In uz, this message translates to:
  /// **'Plastik karta'**
  String get payCard;

  /// No description provided for @payDeferred.
  ///
  /// In uz, this message translates to:
  /// **'Kechiktirilgan to\'lov'**
  String get payDeferred;

  /// No description provided for @loadPaymentType.
  ///
  /// In uz, this message translates to:
  /// **'To\'lov turi'**
  String get loadPaymentType;

  /// No description provided for @loadBodyType.
  ///
  /// In uz, this message translates to:
  /// **'Kerakli kuzov turi'**
  String get loadBodyType;

  /// No description provided for @loadBodyAny.
  ///
  /// In uz, this message translates to:
  /// **'Farqi yo\'q'**
  String get loadBodyAny;

  /// No description provided for @loadPosted.
  ///
  /// In uz, this message translates to:
  /// **'Yuk joylandi'**
  String get loadPosted;

  /// No description provided for @loadEdit.
  ///
  /// In uz, this message translates to:
  /// **'Yukni tahrirlash'**
  String get loadEdit;

  /// No description provided for @loadUpdated.
  ///
  /// In uz, this message translates to:
  /// **'Yuk yangilandi'**
  String get loadUpdated;

  /// No description provided for @loadDistance.
  ///
  /// In uz, this message translates to:
  /// **'{km} km'**
  String loadDistance(String km);

  /// No description provided for @loadApply.
  ///
  /// In uz, this message translates to:
  /// **'Ariza topshirish'**
  String get loadApply;

  /// No description provided for @loadApplyPrice.
  ///
  /// In uz, this message translates to:
  /// **'Taklif narxi'**
  String get loadApplyPrice;

  /// No description provided for @loadApplied.
  ///
  /// In uz, this message translates to:
  /// **'Ariza yuborildi'**
  String get loadApplied;

  /// No description provided for @bidsTitle.
  ///
  /// In uz, this message translates to:
  /// **'Kelgan takliflar'**
  String get bidsTitle;

  /// No description provided for @bidsEmpty.
  ///
  /// In uz, this message translates to:
  /// **'Hozircha taklif yo\'q'**
  String get bidsEmpty;

  /// No description provided for @bidAccept.
  ///
  /// In uz, this message translates to:
  /// **'Qabul qilish'**
  String get bidAccept;

  /// No description provided for @bidAcceptConfirm.
  ///
  /// In uz, this message translates to:
  /// **'Bu taklifni qabul qilasizmi? Reys yaratiladi va boshqa takliflar rad etiladi.'**
  String get bidAcceptConfirm;

  /// No description provided for @bidAccepted.
  ///
  /// In uz, this message translates to:
  /// **'Taklif qabul qilindi'**
  String get bidAccepted;

  /// No description provided for @bidStatusPENDING.
  ///
  /// In uz, this message translates to:
  /// **'Kutilmoqda'**
  String get bidStatusPENDING;

  /// No description provided for @bidStatusACCEPTED.
  ///
  /// In uz, this message translates to:
  /// **'Qabul qilingan'**
  String get bidStatusACCEPTED;

  /// No description provided for @bidStatusREJECTED.
  ///
  /// In uz, this message translates to:
  /// **'Rad etilgan'**
  String get bidStatusREJECTED;

  /// No description provided for @loadNeedsVerification.
  ///
  /// In uz, this message translates to:
  /// **'Ariza topshirish uchun avval tasdiqlanishingiz kerak'**
  String get loadNeedsVerification;

  /// No description provided for @cargoGENERAL.
  ///
  /// In uz, this message translates to:
  /// **'Umumiy yuk'**
  String get cargoGENERAL;

  /// No description provided for @cargoPERISHABLE.
  ///
  /// In uz, this message translates to:
  /// **'Tez buziluvchi'**
  String get cargoPERISHABLE;

  /// No description provided for @cargoFRAGILE.
  ///
  /// In uz, this message translates to:
  /// **'Mo\'rt'**
  String get cargoFRAGILE;

  /// No description provided for @cargoHAZARDOUS.
  ///
  /// In uz, this message translates to:
  /// **'Xavfli'**
  String get cargoHAZARDOUS;

  /// No description provided for @cargoBULK.
  ///
  /// In uz, this message translates to:
  /// **'Sochma'**
  String get cargoBULK;

  /// No description provided for @cargoLIQUID.
  ///
  /// In uz, this message translates to:
  /// **'Suyuq'**
  String get cargoLIQUID;

  /// No description provided for @cargoOVERSIZED.
  ///
  /// In uz, this message translates to:
  /// **'Gabaritdan katta'**
  String get cargoOVERSIZED;

  /// No description provided for @cargoLIVESTOCK.
  ///
  /// In uz, this message translates to:
  /// **'Tirik mol'**
  String get cargoLIVESTOCK;

  /// No description provided for @searchTitle.
  ///
  /// In uz, this message translates to:
  /// **'Qidiruv'**
  String get searchTitle;

  /// No description provided for @searchHint.
  ///
  /// In uz, this message translates to:
  /// **'Shahar yoki yuk nomi'**
  String get searchHint;

  /// No description provided for @searchTrucksHint.
  ///
  /// In uz, this message translates to:
  /// **'Shahar yoki davlat raqami'**
  String get searchTrucksHint;

  /// No description provided for @filterTitle.
  ///
  /// In uz, this message translates to:
  /// **'Filtrlar'**
  String get filterTitle;

  /// No description provided for @filterFrom.
  ///
  /// In uz, this message translates to:
  /// **'Qayerdan'**
  String get filterFrom;

  /// No description provided for @filterTo.
  ///
  /// In uz, this message translates to:
  /// **'Qayerga'**
  String get filterTo;

  /// No description provided for @filterMinPrice.
  ///
  /// In uz, this message translates to:
  /// **'Eng kam narx'**
  String get filterMinPrice;

  /// No description provided for @filterMaxWeight.
  ///
  /// In uz, this message translates to:
  /// **'Eng ko\'p og\'irlik'**
  String get filterMaxWeight;

  /// No description provided for @filterMinCapacity.
  ///
  /// In uz, this message translates to:
  /// **'Eng kam sig\'im (kg)'**
  String get filterMinCapacity;

  /// No description provided for @filterVehicleType.
  ///
  /// In uz, this message translates to:
  /// **'Kuzov turi'**
  String get filterVehicleType;

  /// No description provided for @filterDate.
  ///
  /// In uz, this message translates to:
  /// **'Sana'**
  String get filterDate;

  /// No description provided for @sortTitle.
  ///
  /// In uz, this message translates to:
  /// **'Saralash'**
  String get sortTitle;

  /// No description provided for @sortNewest.
  ///
  /// In uz, this message translates to:
  /// **'Eng yangi'**
  String get sortNewest;

  /// No description provided for @sortCapacityDesc.
  ///
  /// In uz, this message translates to:
  /// **'Sig\'im: kattadan'**
  String get sortCapacityDesc;

  /// No description provided for @sortBudgetDesc.
  ///
  /// In uz, this message translates to:
  /// **'Narx: yuqoridan'**
  String get sortBudgetDesc;

  /// No description provided for @sortBudgetAsc.
  ///
  /// In uz, this message translates to:
  /// **'Narx: pastdan'**
  String get sortBudgetAsc;

  /// No description provided for @sortPickupSoonest.
  ///
  /// In uz, this message translates to:
  /// **'Eng yaqin sana'**
  String get sortPickupSoonest;

  /// No description provided for @sortDistance.
  ///
  /// In uz, this message translates to:
  /// **'Masofa'**
  String get sortDistance;

  /// No description provided for @filterResults.
  ///
  /// In uz, this message translates to:
  /// **'{count} ta natija'**
  String filterResults(int count);

  /// No description provided for @listingsTitle.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh transportlar'**
  String get listingsTitle;

  /// No description provided for @listingPublish.
  ///
  /// In uz, this message translates to:
  /// **'Transportni e\'lon qilish'**
  String get listingPublish;

  /// No description provided for @listingFrom.
  ///
  /// In uz, this message translates to:
  /// **'Qayerdan'**
  String get listingFrom;

  /// No description provided for @listingTo.
  ///
  /// In uz, this message translates to:
  /// **'Qayerga'**
  String get listingTo;

  /// No description provided for @listingAvailableFrom.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh vaqti boshlanishi'**
  String get listingAvailableFrom;

  /// No description provided for @listingAvailableUntil.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh vaqti tugashi'**
  String get listingAvailableUntil;

  /// No description provided for @listingFreeCapacity.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh sig\'im (kg)'**
  String get listingFreeCapacity;

  /// No description provided for @listingFreeVolume.
  ///
  /// In uz, this message translates to:
  /// **'Bo\'sh hajm (m³)'**
  String get listingFreeVolume;

  /// No description provided for @listingPricePerKm.
  ///
  /// In uz, this message translates to:
  /// **'1 km uchun narx'**
  String get listingPricePerKm;

  /// No description provided for @listingNote.
  ///
  /// In uz, this message translates to:
  /// **'Izoh'**
  String get listingNote;

  /// No description provided for @listingPublished.
  ///
  /// In uz, this message translates to:
  /// **'E\'lon joylandi'**
  String get listingPublished;

  /// No description provided for @listingAnyDestination.
  ///
  /// In uz, this message translates to:
  /// **'Yo\'nalish muhim emas'**
  String get listingAnyDestination;

  /// No description provided for @listingCancel.
  ///
  /// In uz, this message translates to:
  /// **'E\'lonni bekor qilish'**
  String get listingCancel;

  /// No description provided for @tripsTitle.
  ///
  /// In uz, this message translates to:
  /// **'Reyslar'**
  String get tripsTitle;

  /// No description provided for @tripActive.
  ///
  /// In uz, this message translates to:
  /// **'Faol'**
  String get tripActive;

  /// No description provided for @tripAll.
  ///
  /// In uz, this message translates to:
  /// **'Barchasi'**
  String get tripAll;

  /// No description provided for @tripStatusASSIGNED.
  ///
  /// In uz, this message translates to:
  /// **'Tayinlangan'**
  String get tripStatusASSIGNED;

  /// No description provided for @tripStatusAT_PICKUP.
  ///
  /// In uz, this message translates to:
  /// **'Yuklashda'**
  String get tripStatusAT_PICKUP;

  /// No description provided for @tripStatusLOADED.
  ///
  /// In uz, this message translates to:
  /// **'Yuklandi'**
  String get tripStatusLOADED;

  /// No description provided for @tripStatusIN_TRANSIT.
  ///
  /// In uz, this message translates to:
  /// **'Yo\'lda'**
  String get tripStatusIN_TRANSIT;

  /// No description provided for @tripStatusAT_DROPOFF.
  ///
  /// In uz, this message translates to:
  /// **'Tushirishda'**
  String get tripStatusAT_DROPOFF;

  /// No description provided for @tripStatusDELIVERED.
  ///
  /// In uz, this message translates to:
  /// **'Yetkazilgan'**
  String get tripStatusDELIVERED;

  /// No description provided for @tripStatusCANCELLED.
  ///
  /// In uz, this message translates to:
  /// **'Bekor qilingan'**
  String get tripStatusCANCELLED;

  /// No description provided for @loadStatusDRAFT.
  ///
  /// In uz, this message translates to:
  /// **'Qoralama'**
  String get loadStatusDRAFT;

  /// No description provided for @loadStatusOPEN.
  ///
  /// In uz, this message translates to:
  /// **'Ochiq'**
  String get loadStatusOPEN;

  /// No description provided for @loadStatusMATCHED.
  ///
  /// In uz, this message translates to:
  /// **'Topilgan'**
  String get loadStatusMATCHED;

  /// No description provided for @loadStatusIN_TRANSIT.
  ///
  /// In uz, this message translates to:
  /// **'Yo\'lda'**
  String get loadStatusIN_TRANSIT;

  /// No description provided for @loadStatusDELIVERED.
  ///
  /// In uz, this message translates to:
  /// **'Yetkazilgan'**
  String get loadStatusDELIVERED;

  /// No description provided for @loadStatusCANCELLED.
  ///
  /// In uz, this message translates to:
  /// **'Bekor qilingan'**
  String get loadStatusCANCELLED;

  /// No description provided for @loadStatusEXPIRED.
  ///
  /// In uz, this message translates to:
  /// **'Muddati tugagan'**
  String get loadStatusEXPIRED;

  /// No description provided for @listingStatusACTIVE.
  ///
  /// In uz, this message translates to:
  /// **'Faol'**
  String get listingStatusACTIVE;

  /// No description provided for @listingStatusBOOKED.
  ///
  /// In uz, this message translates to:
  /// **'Band'**
  String get listingStatusBOOKED;

  /// No description provided for @listingStatusEXPIRED.
  ///
  /// In uz, this message translates to:
  /// **'Muddati tugagan'**
  String get listingStatusEXPIRED;

  /// No description provided for @listingStatusCANCELLED.
  ///
  /// In uz, this message translates to:
  /// **'Bekor qilingan'**
  String get listingStatusCANCELLED;

  /// No description provided for @tripUpdateStatus.
  ///
  /// In uz, this message translates to:
  /// **'Holatni yangilash'**
  String get tripUpdateStatus;

  /// No description provided for @tripPlannedKm.
  ///
  /// In uz, this message translates to:
  /// **'Masofa'**
  String get tripPlannedKm;

  /// No description provided for @tripAgreedPrice.
  ///
  /// In uz, this message translates to:
  /// **'Kelishilgan narx'**
  String get tripAgreedPrice;

  /// No description provided for @listingOffer.
  ///
  /// In uz, this message translates to:
  /// **'Taklif'**
  String get listingOffer;

  /// No description provided for @bidMessage.
  ///
  /// In uz, this message translates to:
  /// **'Izoh'**
  String get bidMessage;

  /// No description provided for @vehicleTrailer.
  ///
  /// In uz, this message translates to:
  /// **'Tirkama'**
  String get vehicleTrailer;

  /// No description provided for @profileRating.
  ///
  /// In uz, this message translates to:
  /// **'Reyting'**
  String get profileRating;

  /// No description provided for @notificationsTitle.
  ///
  /// In uz, this message translates to:
  /// **'Bildirishnomalar'**
  String get notificationsTitle;

  /// No description provided for @notificationsEmpty.
  ///
  /// In uz, this message translates to:
  /// **'Bildirishnomalar yo\'q'**
  String get notificationsEmpty;

  /// No description provided for @notificationsMarkAllRead.
  ///
  /// In uz, this message translates to:
  /// **'Barchasini o\'qilgan deb belgilash'**
  String get notificationsMarkAllRead;

  /// No description provided for @profileTitle.
  ///
  /// In uz, this message translates to:
  /// **'Profil'**
  String get profileTitle;

  /// No description provided for @profileName.
  ///
  /// In uz, this message translates to:
  /// **'Ism familiya'**
  String get profileName;

  /// No description provided for @profileCompany.
  ///
  /// In uz, this message translates to:
  /// **'Kompaniya'**
  String get profileCompany;

  /// No description provided for @profileTaxId.
  ///
  /// In uz, this message translates to:
  /// **'STIR'**
  String get profileTaxId;

  /// No description provided for @profileLanguage.
  ///
  /// In uz, this message translates to:
  /// **'Til'**
  String get profileLanguage;

  /// No description provided for @profileSaved.
  ///
  /// In uz, this message translates to:
  /// **'Saqlandi'**
  String get profileSaved;

  /// No description provided for @profileSignOutConfirm.
  ///
  /// In uz, this message translates to:
  /// **'Hisobdan chiqmoqchimisiz?'**
  String get profileSignOutConfirm;

  /// No description provided for @profileMyVehicles.
  ///
  /// In uz, this message translates to:
  /// **'Mening transportlarim'**
  String get profileMyVehicles;

  /// No description provided for @profileVerification.
  ///
  /// In uz, this message translates to:
  /// **'Tasdiqlash holati'**
  String get profileVerification;

  /// No description provided for @currencyUZS.
  ///
  /// In uz, this message translates to:
  /// **'so\'m'**
  String get currencyUZS;

  /// No description provided for @currencyUSD.
  ///
  /// In uz, this message translates to:
  /// **'\$'**
  String get currencyUSD;

  /// No description provided for @currencyLabel.
  ///
  /// In uz, this message translates to:
  /// **'Valyuta'**
  String get currencyLabel;
}

class _LDelegate extends LocalizationsDelegate<L> {
  const _LDelegate();

  @override
  Future<L> load(Locale locale) {
    return SynchronousFuture<L>(lookupL(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'ru', 'uz'].contains(locale.languageCode);

  @override
  bool shouldReload(_LDelegate old) => false;
}

L lookupL(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return LEn();
    case 'ru':
      return LRu();
    case 'uz':
      return LUz();
  }

  throw FlutterError(
    'L.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
