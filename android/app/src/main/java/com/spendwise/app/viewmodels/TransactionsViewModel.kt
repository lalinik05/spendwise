package com.spendwise.app.viewmodels

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.spendwise.app.SpendWiseApp
import com.spendwise.app.api.TransactionDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.time.YearMonth

class TransactionsViewModel(app: Application) : AndroidViewModel(app) {

    private val repo = (app as SpendWiseApp).financeRepository
    private val _items = MutableStateFlow<LoadState<List<TransactionDto>>>(LoadState.Loading)
    val items: StateFlow<LoadState<List<TransactionDto>>> = _items

    private val _period = MutableStateFlow(YearMonth.now())
    val period: StateFlow<YearMonth> = _period.asStateFlow()

    fun shiftMonth(delta: Long) {
        _period.value = _period.value.plusMonths(delta)
        refresh()
    }

    fun refresh() {
        viewModelScope.launch {
            _items.value = LoadState.Loading
            try {
                val ym = _period.value
                _items.value = LoadState.Ready(repo.transactions(ym.year, ym.monthValue))
            } catch (e: Exception) {
                _items.value = LoadState.Error(e.message ?: "error")
            }
        }
    }

    fun delete(id: Int, onDone: () -> Unit) {
        viewModelScope.launch {
            try {
                repo.deleteTransaction(id)
                refresh()
                onDone()
            } catch (_: Exception) { }
        }
    }

    fun addExpense(amount: Double, desc: String, onDone: () -> Unit) {
        viewModelScope.launch {
            try {
                repo.addExpense(amount, "expense", "Other", desc)
                refresh()
                onDone()
            } catch (_: Exception) { }
        }
    }
}
