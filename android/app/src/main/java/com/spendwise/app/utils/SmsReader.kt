package com.spendwise.app.utils

import android.content.Context
import android.provider.Telephony
import java.util.concurrent.TimeUnit

object SmsReader {

    // ✅ Financial transaction keywords
    private val financialKeywords = listOf(
        "credited",
        "debited",
        "spent",
        "paid",
        "received",
        "withdrawn",
        "upi",
        "txn",
        "transaction",
        "purchase",
        "sent rs",
        "received rs",
        "payment",
        "salary"
    )

    // ❌ Ignore junk / OTP / spam messages
    private val blockedKeywords = listOf(
        "otp",
        "one time password",
        "verification code",
        "approve transaction",
        "do not share",
        "recharge successful",
        "daily data",
        "valid till",
        "offer",
        "sale",
        "coupon",
        "reward",
        "cashback won",
        "congratulations",
        "kyc",
        "update pan",
        "login alert",
        "promo"
    )

    fun recentFinancialBodies(
        context: Context,
        limit: Int = 20
    ): List<String> {

        val results = mutableListOf<String>()

        // ✅ Only last 30 days
        val thirtyDaysAgo =
            System.currentTimeMillis() -
                    TimeUnit.DAYS.toMillis(30)

        val cursor = context.contentResolver.query(
            Telephony.Sms.Inbox.CONTENT_URI,
            arrayOf(
                Telephony.Sms.BODY,
                Telephony.Sms.DATE
            ),
            "${Telephony.Sms.DATE} > ?",
            arrayOf(thirtyDaysAgo.toString()),
            "${Telephony.Sms.DATE} DESC"
        ) ?: return results

        cursor.use {

            val bodyIndex =
                it.getColumnIndexOrThrow(Telephony.Sms.BODY)

            while (it.moveToNext() && results.size < limit) {

                val body =
                    it.getString(bodyIndex)?.trim()
                        ?: continue

                val lower = body.lowercase()

                // ❌ Skip blocked spam/OTP messages
                val isBlocked =
                    blockedKeywords.any { keyword ->
                        lower.contains(keyword)
                    }

                if (isBlocked) {
                    continue
                }

                // ✅ Keep only financial messages
                val isFinancial =
                    financialKeywords.any { keyword ->
                        lower.contains(keyword)
                    }

                if (!isFinancial) {
                    continue
                }

                // ✅ Ignore tiny useless alerts
                if (body.length < 15) {
                    continue
                }

                results.add(body)
            }
        }

        return results
    }
}