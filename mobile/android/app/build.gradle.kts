import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// Upload-key material, kept out of the repository. `android/.gitignore` already
// excludes key.properties and every *.jks/*.keystore, so the file below exists
// only on the machine that signs releases.
//
// Create it once (the keystore password is yours alone — losing it means no
// further update to this listing can ever be published):
//
//   keytool -genkey -v -keystore ~/ai-cargo-upload.jks \
//           -keyalg RSA -keysize 2048 -validity 10000 -alias upload
//
//   android/key.properties:
//     storeFile=/Users/you/ai-cargo-upload.jks
//     storePassword=...
//     keyAlias=upload
//     keyPassword=...
val keystoreProperties = Properties().apply {
    val file = rootProject.file("key.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

android {
    namespace = "uz.aicargo.ai_cargo"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "uz.aicargo.ai_cargo"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            // Only configured when key.properties is present. Without it the
            // block stays empty and the release build falls back to the debug
            // key below, so a checkout with no key material still builds.
            keystoreProperties.getProperty("storeFile")?.let {
                storeFile = file(it)
                storePassword = keystoreProperties.getProperty("storePassword")
                keyAlias = keystoreProperties.getProperty("keyAlias")
                keyPassword = keystoreProperties.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            // Signed with the upload key when one is configured. The debug
            // fallback keeps `flutter run --release` working on a machine that
            // has no key material — but Play rejects a debug-signed upload, so
            // a real release needs android/key.properties.
            signingConfig = if (keystoreProperties.getProperty("storeFile") != null) {
                signingConfigs.getByName("release")
            } else {
                signingConfigs.getByName("debug")
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
