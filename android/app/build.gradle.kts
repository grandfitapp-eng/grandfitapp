plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
}

// O endereço do servidor e a assinatura chegam de fora: este repositório é público.
val servidor = providers.environmentVariable("GRANDFIT_API_URL").orElse("http://10.0.2.2:8080")
val chave = providers.environmentVariable("GRANDFIT_ANDROID_KEYSTORE")

android {
    namespace = "app.grandfit"
    compileSdk { version = release(37) { minorApiLevel = 1 } }

    defaultConfig {
        applicationId = "app.grandfit"
        minSdk = 31
        targetSdk = 36
        versionCode = providers.environmentVariable("GITHUB_RUN_NUMBER").orElse("1").get().toInt()
        versionName = "0.1.$versionCode"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField("String", "SERVIDOR", "\"${servidor.get().trimEnd('/')}\"")
    }

    signingConfigs {
        if (chave.isPresent) {
            create("entrega") {
                storeFile = file(chave.get())
                storeType = "PKCS12"
                storePassword = providers.environmentVariable("GRANDFIT_ANDROID_SENHA").get()
                keyAlias = "grandfit"
                keyPassword = storePassword
            }
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".teste"
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "regras.pro")
            ndk { abiFilters += setOf("arm64-v8a", "armeabi-v7a") }
            signingConfig = signingConfigs.findByName("entrega")
        }
        // Iguais ao que é entregue, mas falam com o servidor de teste: um gera o perfil de abertura, o outro mede.
        create("perfil") {
            initWith(getByName("release"))
            applicationIdSuffix = ".medida"
            isMinifyEnabled = false
            isShrinkResources = false
            signingConfig = signingConfigs.getByName("debug")
            ndk { abiFilters += "x86_64" }
        }
        create("medida") {
            initWith(getByName("release"))
            applicationIdSuffix = ".medida"
            signingConfig = signingConfigs.getByName("debug")
            ndk { abiFilters += "x86_64" }
        }
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }

    lint {
        warningsAsErrors = false
        abortOnError = true
        disable += setOf("OldTargetApi", "GradleDependency", "AndroidGradlePluginVersion", "NewerVersionAvailable")
    }
}

dependencies {
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.foundation)
    implementation(libs.activity.compose)
    implementation(libs.lifecycle.viewmodel)
    implementation(libs.lifecycle.runtime)
    implementation(libs.core.ktx)
    implementation(libs.splashscreen)
    implementation(libs.profileinstaller)
    implementation(libs.okhttp)
    implementation(libs.coil.compose)
    implementation(libs.coil.okhttp)
    implementation(libs.coil.gif)
    implementation(libs.camera.core)
    implementation(libs.camera.camera2)
    implementation(libs.camera.lifecycle)
    implementation(libs.camera.compose)
    implementation(libs.zxing)
    implementation(libs.serialization.json)
    implementation(libs.coroutines.android)
    debugImplementation(libs.compose.test.manifest)
    testImplementation(libs.junit)
    androidTestImplementation(platform(libs.compose.bom))
    androidTestImplementation(libs.compose.test.junit4)
    androidTestImplementation(libs.test.junit)
    androidTestImplementation(libs.test.runner)
}
