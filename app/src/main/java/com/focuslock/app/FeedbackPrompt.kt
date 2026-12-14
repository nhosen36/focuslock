package com.focuslock.app

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import androidx.compose.foundation.layout.*
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.android.play.core.review.ReviewManagerFactory

/**
 * Policy-compliant periodic feedback & Play Store review prompt.
 *
 * Rules:
 * - Only asks active users who have completed at least [MIN_SESSIONS] focus sessions.
 * - Repeats at most once every [COOLDOWN_DAYS] days (3 weeks), never nagging.
 * - Triggered only after a session ends (once the user returns home), never during focus.
 * - Uses Google Play's official In-App Review API with fallback to Play Store + email feedback.
 */
object FeedbackManager {
    private const val PREFS = "feedback_prefs"
    private const val KEY_LAST_PROMPT_MS = "last_prompt_ms"
    private const val KEY_SESSIONS_AT_LAST_PROMPT = "sessions_at_last_prompt"
    private const val MIN_SESSIONS = 3
    private const val COOLDOWN_DAYS = 21L
    private const val COOLDOWN_MS = COOLDOWN_DAYS * 24L * 60L * 60L * 1000L
    private const val SUPPORT_EMAIL = "dreamweaveritteam@gmail.com"

    fun shouldAsk(context: Context, stats: StatsStore): Boolean {
        val totalSessions = stats.totalSessions()
        if (totalSessions < MIN_SESSIONS) return false
        val p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val lastMs = p.getLong(KEY_LAST_PROMPT_MS, 0L)
        if (lastMs == 0L) return true
        val elapsed = System.currentTimeMillis() - lastMs
        val lastSessions = p.getInt(KEY_SESSIONS_AT_LAST_PROMPT, 0)
        // Require at least 3 weeks elapsed AND at least 1 new session since the previous prompt.
        return elapsed >= COOLDOWN_MS && totalSessions > lastSessions
    }

    fun markAsked(context: Context, stats: StatsStore) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putLong(KEY_LAST_PROMPT_MS, System.currentTimeMillis())
            .putInt(KEY_SESSIONS_AT_LAST_PROMPT, stats.totalSessions())
            .apply()
    }

    fun launchInAppReview(activity: Activity) {
        try {
            val manager = ReviewManagerFactory.create(activity)
            manager.requestReviewFlow().addOnCompleteListener { task ->
                if (task.isSuccessful) {
                    manager.launchReviewFlow(activity, task.result)
                } else {
                    openPlayStoreListing(activity)
                }
            }
        } catch (_: Exception) {
            openPlayStoreListing(activity)
        }
    }

    fun openPlayStoreListing(context: Context) {
        val pkg = context.packageName
        try {
            context.startActivity(
                Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$pkg"))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
        } catch (_: Exception) {
            context.safeStart(
                Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=$pkg"))
            )
        }
    }

    fun sendFeedbackEmail(context: Context) {
        val body = "\n\n---\nApp: FocusLock (${context.packageName})\nAndroid: ${Build.VERSION.RELEASE} (SDK ${Build.VERSION.SDK_INT})\nDevice: ${Build.MANUFACTURER} ${Build.MODEL}"
        val uri = Uri.parse(
            "mailto:$SUPPORT_EMAIL?subject=${Uri.encode("FocusLock Feedback")}&body=${Uri.encode(body)}"
        )
        context.safeStart(Intent(Intent.ACTION_SENDTO, uri))
    }
}

@Composable
fun FeedbackDialog(
    onRate: () -> Unit,
    onEmailFeedback: () -> Unit,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = BgMid,
        title = {
            Text(
                "How is FocusLock working for you?",
                fontFamily = SerifFont,
                fontSize = 22.sp,
                color = Fg
            )
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(
                    "Your feedback helps us improve FocusLock for students and deep workers. You can rate us on Google Play or send suggestions directly to our team.",
                    color = Muted,
                    fontSize = 14.sp
                )
                PrimaryPillButton(
                    text = "Rate on Google Play",
                    modifier = Modifier.fillMaxWidth(),
                    onClick = onRate
                )
                SecondaryPillButton(
                    text = "Send Feedback Email",
                    modifier = Modifier.fillMaxWidth(),
                    textColor = Fg,
                    borderColor = Accent.copy(alpha = 0.4f),
                    onClick = onEmailFeedback
                )
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) {
                Text("Not now", color = Muted, fontWeight = FontWeight.Medium)
            }
        }
    )
}
