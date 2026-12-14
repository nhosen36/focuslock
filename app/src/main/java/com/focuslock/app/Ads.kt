package com.focuslock.app

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.content.pm.ApplicationInfo
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.viewinterop.AndroidView
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.AdSize
import com.google.android.gms.ads.AdView
import com.google.android.gms.ads.MobileAds
import com.google.android.ump.ConsentRequestParameters
import com.google.android.ump.UserMessagingPlatform

tailrec fun Context.findActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.findActivity()
    else -> null
}

/**
 * Ads appear only for free users (see RemoteFlags & Entitlement), and only on Stats, Awards, and Style tabs.
 * Never on the Focus screen, during a locked session, or on the Breathing screen.
 *
 * Uses Google's public TEST banner ID automatically in debug builds (to protect against accidental invalid clicks)
 * and the real production AdMob Banner Unit ID in signed Play Store release builds.
 */
object Ads {
    const val PROD_BANNER_ID = "ca-app-pub-5143929087356841/4551453556"
    const val TEST_BANNER_ID = "ca-app-pub-3940256099942544/6300978111"

    private var started = false
    var ready by mutableStateOf(false); private set

    fun bannerIdFor(context: Context): String {
        val isDebug = (context.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0
        return if (isDebug) TEST_BANNER_ID else PROD_BANNER_ID
    }

    /** Shows Google's consent form where required (EEA/UK), then starts the Ads SDK. Runs only when ads are needed. */
    fun ensureInit(activity: Activity) {
        if (started) return
        started = true
        val info = UserMessagingPlatform.getConsentInformation(activity)
        fun startIfAllowed() {
            if (info.canRequestAds() && !ready) {
                MobileAds.initialize(activity)
                ready = true
            }
        }
        startIfAllowed()
        info.requestConsentInfoUpdate(activity, ConsentRequestParameters.Builder().build(), {
            UserMessagingPlatform.loadAndShowConsentFormIfRequired(activity) {
                startIfAllowed()
            }
        }, {
            started = false
            startIfAllowed()
        })
    }
}

@Composable
fun AdArea(onUpgrade: () -> Unit) {
    if (!Entitlement.showAds()) return
    val ctx = LocalContext.current
    LaunchedEffect(Unit) { ctx.findActivity()?.let { Ads.ensureInit(it) } }
    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Link("Remove ads", color = Accent, size = 12, onClick = onUpgrade)
        if (Ads.ready) {
            AndroidView(
                modifier = Modifier.fillMaxWidth(),
                factory = { c ->
                    val dm = c.resources.displayMetrics
                    val widthDp = ((dm.widthPixels / dm.density).toInt() - 40).coerceAtLeast(320)
                    val adaptiveSize = AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(c, widthDp)
                    AdView(c).apply {
                        setAdSize(adaptiveSize)
                        adUnitId = Ads.bannerIdFor(c)
                        loadAd(AdRequest.Builder().build())
                    }
                }
            )
        }
    }
}
