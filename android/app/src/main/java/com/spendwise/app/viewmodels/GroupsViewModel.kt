package com.spendwise.app.viewmodels

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.spendwise.app.SpendWiseApp
import com.spendwise.app.api.GroupDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

class GroupsViewModel(app: Application) : AndroidViewModel(app) {

    private val repo = (app as SpendWiseApp).financeRepository
    private val _groups = MutableStateFlow<LoadState<List<GroupDto>>>(LoadState.Loading)
    val groups: StateFlow<LoadState<List<GroupDto>>> = _groups

    fun refresh() {
        viewModelScope.launch {
            _groups.value = LoadState.Loading
            try {
                _groups.value = LoadState.Ready(repo.groups())
            } catch (e: Exception) {
                _groups.value = LoadState.Error(e.message ?: "error")
            }
        }
    }

    fun create(name: String, onDone: () -> Unit) {
        viewModelScope.launch {
            try {
                repo.createGroup(name)
                refresh()
                onDone()
            } catch (_: Exception) { }
        }
    }
}
