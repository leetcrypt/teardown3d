plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// The server URL and token are passed at build time (never committed). 100.64.0.1 is a placeholder:
// pass your own -Pt3dBase and put the same host in res/xml/network_security_config.xml.
//   ./gradlew assembleDebug -Pt3dToken=$(cat ~/.config/t3d/token) -Pt3dBase=http://<server-address>:8810/
val t3dBase = (project.findProperty("t3dBase") as String?) ?: "http://100.64.0.1:8810/"
val t3dToken = (project.findProperty("t3dToken") as String?) ?: ""

android {
    namespace = "dev.teardown3d.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.teardown3d.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        buildConfigField("String", "T3D_BASE", "\"$t3dBase\"")
        buildConfigField("String", "T3D_TOKEN", "\"$t3dToken\"")
    }
    buildFeatures { buildConfig = true }
    buildTypes { release { isMinifyEnabled = false } }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")   // FileProvider for the camera photo
}
