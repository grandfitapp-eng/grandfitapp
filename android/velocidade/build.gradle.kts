plugins {
    alias(libs.plugins.android.test)
}

// Mede a abertura do app e gera o perfil que o Android usa para abri-lo mais rápido.
android {
    namespace = "app.grandfit.velocidade"
    compileSdk { version = release(37) { minorApiLevel = 1 } }
    targetProjectPath = ":app"

    defaultConfig {
        minSdk = 31
        targetSdk = 36
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // O celular virtual serve para comparar uma versão com a outra, não para dizer o tempo real.
        testInstrumentationRunnerArguments["androidx.benchmark.suppressErrors"] = "EMULATOR"
    }

    buildTypes {
        create("perfil") { signingConfig = signingConfigs.getByName("debug") }
        create("medida") { signingConfig = signingConfigs.getByName("debug") }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }

    experimentalProperties["android.experimental.self-instrumenting"] = true
}

dependencies {
    implementation(libs.benchmark.macro)
    implementation(libs.uiautomator)
    implementation(libs.test.junit)
    implementation(libs.test.runner)
}
