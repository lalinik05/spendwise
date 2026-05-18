package com.spendwise.app.repository

import com.spendwise.app.api.ApiClient
import com.spendwise.app.api.LoginRequest
import com.spendwise.app.api.RegisterRequest
import com.spendwise.app.api.UserDto
import com.spendwise.app.utils.TokenStore

class AuthRepository(private val tokenStore: TokenStore) {

    private val api = ApiClient.create(tokenStore)

    suspend fun login(email: String, password: String): Result<UserDto> {
        val res = api.login(LoginRequest(email, password))
        return if (res.ok && res.token != null && res.user != null) {
            tokenStore.saveToken(res.token, res.user.name, res.user.email)
            Result.success(res.user)
        } else {
            Result.failure(Exception(res.error ?: "login_failed"))
        }
    }

    suspend fun register(name: String, email: String, password: String): Result<UserDto> {
        val res = api.register(RegisterRequest(name, email, password))
        return if (res.ok && res.token != null && res.user != null) {
            tokenStore.saveToken(res.token, res.user.name, res.user.email)
            Result.success(res.user)
        } else {
            Result.failure(Exception(res.error ?: "register_failed"))
        }
    }

    fun logout() = tokenStore.clear()
}
