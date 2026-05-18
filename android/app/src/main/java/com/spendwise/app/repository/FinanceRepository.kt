package com.spendwise.app.repository

import com.spendwise.app.api.ApiClient
import com.spendwise.app.api.DashboardDto
import com.spendwise.app.api.GroupDto
import com.spendwise.app.api.SmsSyncRequest
import com.spendwise.app.api.TransactionCreateRequest
import com.spendwise.app.api.TransactionDto
import com.spendwise.app.utils.TokenStore
import java.time.LocalDate

class FinanceRepository(private val tokenStore: TokenStore) {

    private val api = ApiClient.create(tokenStore)

    private fun bearer(): String {
        val t = tokenStore.token() ?: error("not_authenticated")
        return "Bearer $t"
    }

    suspend fun dashboard(year: Int? = null, month: Int? = null): DashboardDto {
        val r = api.dashboard(bearer(), year, month)
        return r.dashboard ?: error("dashboard_empty")
    }

    suspend fun transactions(year: Int? = null, month: Int? = null): List<TransactionDto> {
        return api.transactions(bearer(), year, month).transactions.orEmpty()
    }

    suspend fun addExpense(amount: Double, type: String, category: String, description: String): TransactionDto {
        val body = TransactionCreateRequest(
            amount = amount,
            transactionType = type,
            category = category,
            description = description,
            transactionDate = LocalDate.now().toString(),
        )
        val r = api.addTransaction(bearer(), body)
        return r.transaction ?: error("create_failed")
    }

    suspend fun deleteTransaction(id: Int) {
        api.deleteTransaction(bearer(), id)
    }

    suspend fun syncSms(messages: List<String>): Int {
        val r = api.smsSync(bearer(), SmsSyncRequest(messages))
        return r.detected?.size ?: 0
    }

    suspend fun groups(): List<GroupDto> = api.groups(bearer()).groups.orEmpty()

    suspend fun createGroup(name: String): Int {
        val r = api.createGroup(bearer(), mapOf("name" to name))
        return r.groupId ?: error("group_create_failed")
    }
}
