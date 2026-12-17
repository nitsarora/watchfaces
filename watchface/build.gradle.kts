plugins {
    id("com.android.application")
}

android {
    namespace = "com.fieldsport.watchface"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.fieldsport.watchface"
        minSdk = 34          // Wear OS 5+ (Watch Face Format v2)
        targetSdk = 34
        // GitHub Actions passes its run number, so every build has a higher version than the last
        val build = (System.getenv("GITHUB_RUN_NUMBER") ?: "0").toInt()
        versionCode = 100 + build
        versionName = "1.$build"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
