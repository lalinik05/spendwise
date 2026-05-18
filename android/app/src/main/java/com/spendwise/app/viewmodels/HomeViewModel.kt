package com.spendwise.app.viewmodels

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.spendwise.app.SpendWiseApp
import com.spendwise.app.api.DashboardDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.time.YearMonth

sealed class LoadState<out T> {
    data object Loading : LoadState<Nothing>()
    data class Ready<T>(val data: T) : LoadState<T>()
    data class Error(val message: String) : LoadState<Nothing>()
}

class HomeViewModel(app: Application) : AndroidViewModel(app) {

    private val repo = (app as SpendWiseApp).financeRepository
    private val _dash = MutableStateFlow<LoadState<DashboardDto>>(LoadState.Loading)
    val dashboard: StateFlow<LoadState<DashboardDto>> = _dash

    private val _period = MutableStateFlow(YearMonth.now())
    val period: StateFlow<YearMonth> = _period.asStateFlow()

    fun shiftMonth(delta: Long) {
        _period.value = _period.value.plusMonths(delta)
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _dash.value = LoadState.Loading
            try {
                val ym = _period.value
                _dash.value = LoadState.Ready(repo.dashboard(ym.year, ym.monthValue))
            } catch (e: Exception) {
                _dash.value = LoadState.Error(e.message ?: "error")
            }
        }
    }
}
