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
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
