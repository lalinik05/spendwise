package com.spendwise.app.api

import com.google.gson.annotations.SerializedName
import com.spendwise.app.BuildConfig
import com.spendwise.app.utils.TokenStore
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface ApiService {

    @POST("auth/register")
    suspend fun register(@Body body: RegisterRequest): AuthResponse

    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): AuthResponse

    @GET("dashboard")
    suspend fun dashboard(
        @Header("Authorization") bearer: String,
        @Query("year") year: Int? = null,
        @Query("month") month: Int? = null,
    ): DashboardResponse

    @GET("transactions")
    suspend fun transactions(
        @Header("Authorization") bearer: String,
        @Query("year") year: Int? = null,
        @Query("month") month: Int? = null,
    ): TransactionsResponse

    @POST("transactions")
    suspend fun addTransaction(
        @Header("Authorization") bearer: String,
        @Body body: TransactionCreateRequest,
    ): TransactionCreateResponse

    @DELETE("transactions/{id}")
    suspend fun deleteTransaction(
        @Header("Authorization") bearer: String,
        @Path("id") id: Int,
    ): OkResponse

    @POST("sms/sync")
    suspend fun smsSync(@Header("Authorization") bearer: String, @Body body: SmsSyncRequest): SmsSyncResponse

    @GET("groups")
    suspend fun groups(@Header("Authorization") bearer: String): GroupsResponse

    @POST("groups")
    suspend fun createGroup(@Header("Authorization") bearer: String, @Body body: Map<String, String>): GroupCreateResponse
}

data class LoginRequest(val email: String, val password: String)
data class RegisterRequest(val name: String, val email: String, val password: String)
data class AuthResponse(val ok: Boolean, val token: String?, val user: UserDto?, val error: String?)

data class UserDto(
    @SerializedName("user_id") val userId: Int,
    val name: String,
    val email: String,
)

data class DashboardResponse(val ok: Boolean, val dashboard: DashboardDto?)

data class TopMerchantDto(val name: String, val amount: Double)

data class YearlyLineDto(
    val labels: List<String>,
    val amounts: List<Double>,
)

data class InsightDto(val type: String?, val text: String?)

data class DashboardDto(
    val year: Int = 0,
    val month: Int = 0,
    val balance: Double = 0.0,
    @SerializedName("month_balance") val monthBalance: Double = 0.0,
    @SerializedName("month_expense") val monthExpense: Double = 0.0,
    @SerializedName("month_income") val monthIncome: Double = 0.0,
    @SerializedName("financial_score") val financialScore: Int = 0,
    @SerializedName("pie_labels") val pieLabels: List<String>? = null,
    @SerializedName("pie_values") val pieValues: List<Double>? = null,
    @SerializedName("monthly_bar") val monthlyBar: MonthlyBarDto? = null,
    @SerializedName("yearly_line") val yearlyLine: YearlyLineDto? = null,
    @SerializedName("top_merchants") val topMerchants: List<TopMerchantDto>? = null,
    @SerializedName("notifications") val notifications: List<InsightDto>? = null,
)

data class MonthlyBarDto(
    val labels: List<String>,
    val income: List<Double>,
    val expense: List<Double>,
)

data class TransactionsResponse(val ok: Boolean, val transactions: List<TransactionDto>?)
data class TransactionDto(
    @SerializedName("expense_id") val expenseId: Int,
    val amount: Double,
    @SerializedName("transaction_type") val transactionType: String,
    val category: String?,
    val description: String?,
    @SerializedName("transaction_date") val transactionDate: String,
    val source: String?,
)

data class TransactionCreateRequest(
    val amount: Double,
    @SerializedName("transaction_type") val transactionType: String,
    val category: String,
    val description: String,
    @SerializedName("transaction_date") val transactionDate: String,
)

data class TransactionCreateResponse(val ok: Boolean, val transaction: TransactionDto?)
data class OkResponse(val ok: Boolean)
data class SmsSyncRequest(val messages: List<String>)
data class SmsSyncResponse(val ok: Boolean, val detected: List<DetectedDto>?)
data class DetectedDto(val amount: Double, val merchant: String, val category: String, val type: String)

data class GroupsResponse(val ok: Boolean, val groups: List<GroupDto>?)
data class GroupDto(
    @SerializedName("group_id") val groupId: Int,
    val name: String,
    @SerializedName("member_count") val memberCount: Int,
    @SerializedName("total_spent") val totalSpent: Double,
    @SerializedName("you_owe") val youOwe: Double,
)

data class GroupCreateResponse(val ok: Boolean, @SerializedName("group_id") val groupId: Int?)

object ApiClient {
    fun create(tokenStore: TokenStore): ApiService {
        val logging = HttpLoggingInterceptor().apply { level = HttpLoggingInterceptor.Level.BASIC }
        val auth = Interceptor { chain ->
            val t = tokenStore.token()
            val req = if (t != null) {
                chain.request().newBuilder().header("Authorization", "Bearer $t").build()
            } else chain.request()
            chain.proceed(req)
        }
        val client = OkHttpClient.Builder()
            .addInterceptor(auth)
            .addInterceptor(logging)
            .connectTimeout(30, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .build()
        return Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL.trimEnd('/') + "/api/v1/")
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }
}
