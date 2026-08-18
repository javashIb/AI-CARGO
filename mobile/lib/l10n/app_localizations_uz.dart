// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Uzbek (`uz`).
class LUz extends L {
  LUz([String locale = 'uz']) : super(locale);

  @override
  String get appName => 'AI-CARGO';

  @override
  String get tagline =>
      'O\'zbekiston yuk mashinalari 40% masofani bo\'sh bosib o\'tadi. Biz buni AI bilan hal qilamiz.';

  @override
  String get actionContinue => 'Davom etish';

  @override
  String get actionCancel => 'Bekor qilish';

  @override
  String get actionSave => 'Saqlash';

  @override
  String get actionRetry => 'Qayta urinish';

  @override
  String get actionSubmit => 'Yuborish';

  @override
  String get actionDelete => 'O\'chirish';

  @override
  String get actionClose => 'Yopish';

  @override
  String get actionApply => 'Qo\'llash';

  @override
  String get actionReset => 'Tozalash';

  @override
  String get actionSignIn => 'Kirish';

  @override
  String get actionSignOut => 'Chiqish';

  @override
  String get actionSkip => 'O\'tkazib yuborish';

  @override
  String get loading => 'Yuklanmoqda…';

  @override
  String get errorGeneric => 'Xatolik yuz berdi';

  @override
  String get errorNetwork => 'Internet aloqasi yo\'q. Ulanishni tekshiring.';

  @override
  String get errorTimeout => 'Server javob bermadi. Qayta urinib ko\'ring.';

  @override
  String get errorServer =>
      'Serverda xatolik. Birozdan so\'ng urinib ko\'ring.';

  @override
  String get errorNotFound => 'Topilmadi';

  @override
  String get errorNotYours => 'Bu sizga tegishli emas';

  @override
  String get errorForbidden => 'Bunga ruxsatingiz yo\'q';

  @override
  String get errorSessionExpired => 'Seans tugadi. Qaytadan kiring.';

  @override
  String get errorAccountInactive => 'Hisob bloklangan';

  @override
  String get errorOtpInvalid => 'Kod noto\'g\'ri';

  @override
  String get errorOtpExpired => 'Kod muddati tugagan. Yangisini so\'rang.';

  @override
  String get errorOtpAttempts => 'Urinishlar tugadi. Yangi kod so\'rang.';

  @override
  String get errorOtpRateLimited =>
      'Juda ko\'p so\'rov. Birozdan keyin urinib ko\'ring.';

  @override
  String get errorLoadNotOpen => 'Bu yuk endi takliflar qabul qilmaydi';

  @override
  String get errorBidNotPending => 'Bu taklif allaqachon ko\'rib chiqilgan';

  @override
  String get errorTripTransition =>
      'Reys holatini bunday o\'zgartirib bo\'lmaydi';

  @override
  String get errorDocumentsIncomplete => 'Avval barcha hujjatlarni yuklang';

  @override
  String get errorAlreadySubmitted => 'Allaqachon ko\'rib chiqilmoqda';

  @override
  String get errorDocumentLocked =>
      'Ko\'rib chiqish davomida hujjatlarni o\'zgartirib bo\'lmaydi';

  @override
  String get errorReasonRequired => 'Sabab ko\'rsatilishi shart';

  @override
  String get errorBudgetRange =>
      'Maksimal byudjet minimaldan kam bo\'lmasligi kerak';

  @override
  String get errorCapacityExceeds =>
      'Bo\'sh sig\'im transport sig\'imidan oshib ketdi';

  @override
  String get errorWindowInPast => 'Sana kelajakda bo\'lishi kerak';

  @override
  String get errorFxMissing =>
      'Valyuta kursi mavjud emas. Keyinroq urinib ko\'ring.';

  @override
  String get errorStorageUnavailable =>
      'Yuklash hozircha ishlamaydi. Keyinroq urinib ko\'ring.';

  @override
  String get validationRequired => 'To\'ldirilishi shart';

  @override
  String get validationPositive => 'Noldan katta son kiriting';

  @override
  String get validationYear => 'Yil 1950 va 2100 orasida bo\'lishi kerak';

  @override
  String get matchTitle => 'AI mos transportlar';

  @override
  String get matchFind => 'AI orqali mos transport topish';

  @override
  String get matchEmpty => 'Mos transport topilmadi';

  @override
  String matchStats(int count, int ms) {
    return '$count ta transport $ms ms ichida ko\'rib chiqildi';
  }

  @override
  String get matchScore => 'Moslik';

  @override
  String get matchDeadhead => 'Bo\'sh yo\'l';

  @override
  String get matchTotalKm => 'Jami masofa';

  @override
  String get matchSuggested => 'Tavsiya etilgan narx';

  @override
  String get matchBreakdown => 'Baho tarkibi';

  @override
  String get matchBackhaul => 'Qaytish reysi';

  @override
  String reasonBackhaulEliminates(String km) {
    return '$km km bo\'sh yo\'lni yo\'q qiladi';
  }

  @override
  String get reasonReturningEmpty => 'Allaqachon bo\'sh qaytmoqda';

  @override
  String reasonNearby(String km) {
    return 'Olish nuqtasidan $km km';
  }

  @override
  String get reasonWithinBudget => 'Byudjet ichida';

  @override
  String reasonUnderBudget(String pct) {
    return 'Byudjetdan $pct% arzon';
  }

  @override
  String get reasonTopRated => 'Yuqori reytingli tashuvchi';

  @override
  String reasonUtilization(String pct) {
    return '$pct% to\'ldiriladi';
  }

  @override
  String get reasonExperienced => 'Bu yuk turida tajribali';

  @override
  String reasonArrivesEarly(String h) {
    return '$h soat oldin yetib boradi';
  }

  @override
  String get reasonMeetsAll => 'Barcha talablarga javob beradi';

  @override
  String get scoreProximity => 'Yaqinlik';

  @override
  String get scoreBackhaul => 'Qaytish reysi';

  @override
  String get scorePriceFit => 'Narx mosligi';

  @override
  String get scoreReliability => 'Ishonchlilik';

  @override
  String get scoreCapacityFit => 'Sig\'im mosligi';

  @override
  String get scoreCargoAffinity => 'Yuk tajribasi';

  @override
  String get emptyGeneric => 'Hozircha ma\'lumot yo\'q';

  @override
  String get onboardingTitle => 'Xush kelibsiz';

  @override
  String get onboardingSubtitle =>
      'Yuk va transportni AI yordamida bog\'laymiz';

  @override
  String get introFindWork => 'Yo\'nalishingizdagi yuklarni toping';

  @override
  String get introBackhaul => 'Qaytish yo\'lini bo\'sh bosib o\'tmang';

  @override
  String get introVerified => 'Barcha haydovchilar hujjatlari tekshiriladi';

  @override
  String get chooseLanguage => 'Tilni tanlang';

  @override
  String get chooseRole => 'Siz kimsiz?';

  @override
  String get roleDriver => 'Haydovchi';

  @override
  String get roleDriverHint => 'Yuk tashiyman';

  @override
  String get roleShipper => 'Yuk egasi';

  @override
  String get roleShipperHint => 'Yuk jo\'nataman';

  @override
  String get roleLogistician => 'Logist';

  @override
  String get roleLogisticianHint => 'Yuk va transportni bog\'layman';

  @override
  String get roleGuest => 'Mehmon sifatida ko\'rish';

  @override
  String get roleGuestHint => 'Ro\'yxatdan o\'tmasdan ko\'rish';

  @override
  String get loginTitle => 'Kirish';

  @override
  String get loginPhoneLabel => 'Telefon raqami';

  @override
  String get loginPhoneHint => '+998 90 123 45 67';

  @override
  String get loginSendCode => 'Kod yuborish';

  @override
  String get loginCodeTitle => 'Tasdiqlash kodi';

  @override
  String loginCodeSentVia(String phone) {
    return 'Kod Telegram orqali $phone raqamiga yuborildi';
  }

  @override
  String get loginTelegramHint => 'Kod Telegram ilovasiga yuboriladi';

  @override
  String get loginCodeLabel => '6 xonali kod';

  @override
  String get loginVerify => 'Tasdiqlash';

  @override
  String loginResendIn(int seconds) {
    return 'Qayta yuborish $seconds soniyadan keyin';
  }

  @override
  String get loginResend => 'Kodni qayta yuborish';

  @override
  String get loginNoTelegram =>
      'Bu raqamda Telegram yo\'q. Telegram o\'rnatilgan raqamdan foydalaning.';

  @override
  String get loginDemoHint => 'Demo rejim: kod 000000';

  @override
  String get loginInvalidPhone => 'Telefon raqamini to\'liq kiriting';

  @override
  String get loginInvalidCode => 'Kod 6 ta raqamdan iborat bo\'lishi kerak';

  @override
  String get navHome => 'Bosh sahifa';

  @override
  String get navSearch => 'Qidiruv';

  @override
  String get navCargo => 'Yuklar';

  @override
  String get navTrucks => 'Transport';

  @override
  String get navMyLoads => 'Mening yuklarim';

  @override
  String get navTrips => 'Reyslar';

  @override
  String get navMap => 'Xarita';

  @override
  String get navNotifications => 'Bildirishnomalar';

  @override
  String get navAlerts => 'Xabarlar';

  @override
  String get navProfile => 'Profil';

  @override
  String get guestBannerTitle => 'Siz mehmon rejimidasiz';

  @override
  String get guestBannerBody =>
      'Ariza topshirish va yuk joylash uchun ro\'yxatdan o\'ting';

  @override
  String get guestSignUp => 'Ro\'yxatdan o\'tish';

  @override
  String get driverHomeTitle => 'Ish topish';

  @override
  String get driverStatsTrips => 'Reyslar';

  @override
  String get driverStatsRating => 'Reyting';

  @override
  String get driverStatsEarned => 'Daromad';

  @override
  String get driverNoVehicle => 'Avval transportingizni ro\'yxatdan o\'tkazing';

  @override
  String get driverAddVehicle => 'Transport qo\'shish';

  @override
  String get shipperHomeTitle => 'Mening yuklarim';

  @override
  String get shipperPostLoad => 'Yuk joylash';

  @override
  String get shipperStatsOpen => 'Ochiq';

  @override
  String get shipperStatsInTransit => 'Yo\'lda';

  @override
  String get shipperStatsDelivered => 'Yetkazilgan';

  @override
  String get logisticianHomeTitle => 'Bozor';

  @override
  String get logisticianOpenLoads => 'Ochiq yuklar';

  @override
  String get logisticianAvailableTrucks => 'Bo\'sh transportlar';

  @override
  String get logisticianEmptyKmSaved => 'Tejalgan bo\'sh km';

  @override
  String get verificationTitle => 'Tasdiqlash';

  @override
  String get verificationStatusDraft => 'Yuborilmagan';

  @override
  String get verificationStatusPending => 'Tekshirilmoqda';

  @override
  String get verificationStatusApproved => 'Tasdiqlangan';

  @override
  String get verificationStatusRejected => 'Rad etilgan';

  @override
  String get verificationStatusSuspended => 'To\'xtatilgan';

  @override
  String get verificationPendingBody =>
      'Hujjatlaringiz tekshirilmoqda. Odatda 1 ish kuni davom etadi.';

  @override
  String get verificationApprovedBody =>
      'Tasdiqlandingiz. Endi buyurtmalarga ariza topshirishingiz mumkin.';

  @override
  String verificationRejectedBody(String reason) {
    return 'Rad etish sababi: $reason';
  }

  @override
  String get verificationSubmit => 'Tekshiruvga yuborish';

  @override
  String verificationDocumentsProgress(int uploaded, int total) {
    return '$uploaded / $total hujjat yuklandi';
  }

  @override
  String get verificationMissing => 'Yuklanmagan hujjatlar';

  @override
  String get docVehiclePhoto => 'Transport surati';

  @override
  String get docTechPassportFront => 'Tex passport (old tomon)';

  @override
  String get docTechPassportBack => 'Tex passport (orqa tomon)';

  @override
  String get docDriverLicense => 'Haydovchilik guvohnomasi';

  @override
  String get docOther => 'Boshqa hujjat';

  @override
  String get docUpload => 'Yuklash';

  @override
  String get docReplace => 'Almashtirish';

  @override
  String get docTakePhoto => 'Suratga olish';

  @override
  String get docFromGallery => 'Galereyadan tanlash';

  @override
  String get docUploading => 'Yuklanmoqda…';

  @override
  String get docTooLarge => 'Fayl juda katta';

  @override
  String get vehicleTitle => 'Transport';

  @override
  String get vehicleAdd => 'Transport qo\'shish';

  @override
  String get vehiclePlate => 'Davlat raqami';

  @override
  String get vehiclePlateHint => '01 A 777 BC';

  @override
  String get vehicleMake => 'Ishlab chiqaruvchi';

  @override
  String get vehicleModel => 'Model';

  @override
  String get vehicleYear => 'Ishlab chiqarilgan yili';

  @override
  String get vehicleType => 'Kuzov turi';

  @override
  String get vehicleCapacity => 'Yuk ko\'tarish (kg)';

  @override
  String get vehicleVolume => 'Hajm (m³)';

  @override
  String get vehicleHasTrailer => 'Tirkama bor';

  @override
  String get vehicleTrailerType => 'Tirkama turi';

  @override
  String get vehicleHomeBase => 'Doimiy joylashuv';

  @override
  String get vehicleHomeBaseHint =>
      'Bu yerdan qaytish reyslari sizga birinchi bo\'lib taklif qilinadi';

  @override
  String get vehicleCostPerKm => '1 km narxi';

  @override
  String get vehicleSaved => 'Transport saqlandi';

  @override
  String get vTypeTENT => 'Tent';

  @override
  String get vTypeREEFER => 'Refrijerator';

  @override
  String get vTypeFLATBED => 'Ochiq platforma';

  @override
  String get vTypeTANKER => 'Sisterna';

  @override
  String get vTypeCONTAINER => 'Konteyner';

  @override
  String get vTypeDUMP => 'Samosval';

  @override
  String get vTypeBOX => 'Yopiq kuzov';

  @override
  String get vTypeLOWBOY => 'Tral';

  @override
  String get vTypeISOTHERMAL => 'Izotermik';

  @override
  String get vTypeVAN => 'Furgon';

  @override
  String get vTypePLATFORM => 'Platforma';

  @override
  String get vTypeOTHER => 'Boshqa';

  @override
  String get loadsTitle => 'Yuklar';

  @override
  String get loadPost => 'Yuk joylash';

  @override
  String get loadTitleLabel => 'Yuk nomi';

  @override
  String get loadWeight => 'Og\'irligi (kg)';

  @override
  String get loadVolume => 'Hajmi (m³)';

  @override
  String get loadPickupCity => 'Yuklash shahri';

  @override
  String get loadDropoffCity => 'Tushirish shahri';

  @override
  String get loadPickupAddress => 'Yuklash manzili';

  @override
  String get loadDropoffAddress => 'Tushirish manzili';

  @override
  String get loadPickupFrom => 'Yuklash boshlanishi';

  @override
  String get loadPickupUntil => 'Yuklash tugashi';

  @override
  String get loadDeliverBy => 'Yetkazish muddati';

  @override
  String get loadBudget => 'Byudjet';

  @override
  String get loadBudgetMin => 'Eng kam';

  @override
  String get loadBudgetMax => 'Eng ko\'p';

  @override
  String get loadCargoType => 'Yuk turi';

  @override
  String get payCash => 'Naqd pul';

  @override
  String get payTransfer => 'Pul o\'tkazma';

  @override
  String get payCard => 'Plastik karta';

  @override
  String get payDeferred => 'Kechiktirilgan to\'lov';

  @override
  String get loadPaymentType => 'To\'lov turi';

  @override
  String get loadBodyType => 'Kerakli kuzov turi';

  @override
  String get loadBodyAny => 'Farqi yo\'q';

  @override
  String get loadPosted => 'Yuk joylandi';

  @override
  String get loadEdit => 'Yukni tahrirlash';

  @override
  String get loadUpdated => 'Yuk yangilandi';

  @override
  String loadDistance(String km) {
    return '$km km';
  }

  @override
  String get loadApply => 'Ariza topshirish';

  @override
  String get loadApplyPrice => 'Taklif narxi';

  @override
  String get loadApplied => 'Ariza yuborildi';

  @override
  String get bidsTitle => 'Kelgan takliflar';

  @override
  String get bidsEmpty => 'Hozircha taklif yo\'q';

  @override
  String get bidAccept => 'Qabul qilish';

  @override
  String get bidAcceptConfirm =>
      'Bu taklifni qabul qilasizmi? Reys yaratiladi va boshqa takliflar rad etiladi.';

  @override
  String get bidAccepted => 'Taklif qabul qilindi';

  @override
  String get bidStatusPENDING => 'Kutilmoqda';

  @override
  String get bidStatusACCEPTED => 'Qabul qilingan';

  @override
  String get bidStatusREJECTED => 'Rad etilgan';

  @override
  String get loadNeedsVerification =>
      'Ariza topshirish uchun avval tasdiqlanishingiz kerak';

  @override
  String get cargoGENERAL => 'Umumiy yuk';

  @override
  String get cargoPERISHABLE => 'Tez buziluvchi';

  @override
  String get cargoFRAGILE => 'Mo\'rt';

  @override
  String get cargoHAZARDOUS => 'Xavfli';

  @override
  String get cargoBULK => 'Sochma';

  @override
  String get cargoLIQUID => 'Suyuq';

  @override
  String get cargoOVERSIZED => 'Gabaritdan katta';

  @override
  String get cargoLIVESTOCK => 'Tirik mol';

  @override
  String get searchTitle => 'Qidiruv';

  @override
  String get searchHint => 'Shahar yoki yuk nomi';

  @override
  String get searchTrucksHint => 'Shahar yoki davlat raqami';

  @override
  String get filterTitle => 'Filtrlar';

  @override
  String get filterFrom => 'Qayerdan';

  @override
  String get filterTo => 'Qayerga';

  @override
  String get filterMinPrice => 'Eng kam narx';

  @override
  String get filterMaxWeight => 'Eng ko\'p og\'irlik';

  @override
  String get filterMinCapacity => 'Eng kam sig\'im (kg)';

  @override
  String get filterVehicleType => 'Kuzov turi';

  @override
  String get filterDate => 'Sana';

  @override
  String get sortTitle => 'Saralash';

  @override
  String get sortNewest => 'Eng yangi';

  @override
  String get sortCapacityDesc => 'Sig\'im: kattadan';

  @override
  String get sortBudgetDesc => 'Narx: yuqoridan';

  @override
  String get sortBudgetAsc => 'Narx: pastdan';

  @override
  String get sortPickupSoonest => 'Eng yaqin sana';

  @override
  String get sortDistance => 'Masofa';

  @override
  String filterResults(int count) {
    return '$count ta natija';
  }

  @override
  String get listingsTitle => 'Bo\'sh transportlar';

  @override
  String get listingPublish => 'Transportni e\'lon qilish';

  @override
  String get listingFrom => 'Qayerdan';

  @override
  String get listingTo => 'Qayerga';

  @override
  String get listingAvailableFrom => 'Bo\'sh vaqti boshlanishi';

  @override
  String get listingAvailableUntil => 'Bo\'sh vaqti tugashi';

  @override
  String get listingFreeCapacity => 'Bo\'sh sig\'im (kg)';

  @override
  String get listingFreeVolume => 'Bo\'sh hajm (m³)';

  @override
  String get listingPricePerKm => '1 km uchun narx';

  @override
  String get listingNote => 'Izoh';

  @override
  String get listingPublished => 'E\'lon joylandi';

  @override
  String get listingAnyDestination => 'Yo\'nalish muhim emas';

  @override
  String get listingCancel => 'E\'lonni bekor qilish';

  @override
  String get tripsTitle => 'Reyslar';

  @override
  String get tripActive => 'Faol';

  @override
  String get tripAll => 'Barchasi';

  @override
  String get tripStatusASSIGNED => 'Tayinlangan';

  @override
  String get tripStatusAT_PICKUP => 'Yuklashda';

  @override
  String get tripStatusLOADED => 'Yuklandi';

  @override
  String get tripStatusIN_TRANSIT => 'Yo\'lda';

  @override
  String get tripStatusAT_DROPOFF => 'Tushirishda';

  @override
  String get tripStatusDELIVERED => 'Yetkazilgan';

  @override
  String get tripStatusCANCELLED => 'Bekor qilingan';

  @override
  String get loadStatusDRAFT => 'Qoralama';

  @override
  String get loadStatusOPEN => 'Ochiq';

  @override
  String get loadStatusMATCHED => 'Topilgan';

  @override
  String get loadStatusIN_TRANSIT => 'Yo\'lda';

  @override
  String get loadStatusDELIVERED => 'Yetkazilgan';

  @override
  String get loadStatusCANCELLED => 'Bekor qilingan';

  @override
  String get loadStatusEXPIRED => 'Muddati tugagan';

  @override
  String get listingStatusACTIVE => 'Faol';

  @override
  String get listingStatusBOOKED => 'Band';

  @override
  String get listingStatusEXPIRED => 'Muddati tugagan';

  @override
  String get listingStatusCANCELLED => 'Bekor qilingan';

  @override
  String get tripUpdateStatus => 'Holatni yangilash';

  @override
  String get tripPlannedKm => 'Masofa';

  @override
  String get tripAgreedPrice => 'Kelishilgan narx';

  @override
  String get listingOffer => 'Taklif';

  @override
  String get bidMessage => 'Izoh';

  @override
  String get vehicleTrailer => 'Tirkama';

  @override
  String get profileRating => 'Reyting';

  @override
  String get notificationsTitle => 'Bildirishnomalar';

  @override
  String get notificationsEmpty => 'Bildirishnomalar yo\'q';

  @override
  String get notificationsMarkAllRead => 'Barchasini o\'qilgan deb belgilash';

  @override
  String get profileTitle => 'Profil';

  @override
  String get profileName => 'Ism familiya';

  @override
  String get profileCompany => 'Kompaniya';

  @override
  String get profileTaxId => 'STIR';

  @override
  String get profileLanguage => 'Til';

  @override
  String get profileSaved => 'Saqlandi';

  @override
  String get profileSignOutConfirm => 'Hisobdan chiqmoqchimisiz?';

  @override
  String get profileMyVehicles => 'Mening transportlarim';

  @override
  String get profileVerification => 'Tasdiqlash holati';

  @override
  String get currencyUZS => 'so\'m';

  @override
  String get currencyUSD => '\$';

  @override
  String get currencyLabel => 'Valyuta';
}
