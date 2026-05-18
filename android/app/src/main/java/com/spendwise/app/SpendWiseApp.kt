package com.spendwise.app

import android.app.Application
import com.spendwise.app.repository.AuthRepository
import com.spendwise.app.repository.FinanceRepository
import com.spendwise.app.utils.TokenStore

class SpendWiseApp : Application() {
    lateinit var tokenStore: TokenStore
        private set
    lateinit var financeRepository: FinanceRepository
        private set
    lateinit var authRepository: AuthRepository
        private set

    override fun onCreate() {
        super.onCreate()
        tokenStore = TokenStore(this)
        authRepository = AuthRepository(tokenStore)
        financeRepository = FinanceRepository(tokenStore)
    }
}
