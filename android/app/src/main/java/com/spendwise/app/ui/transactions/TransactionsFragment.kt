package com.spendwise.app.ui.transactions

import android.os.Bundle
import android.view.View
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.recyclerview.widget.LinearLayoutManager
import com.spendwise.app.R
import com.spendwise.app.adapters.TransactionsAdapter
import com.spendwise.app.databinding.FragmentTransactionsBinding
import com.spendwise.app.viewmodels.LoadState
import com.spendwise.app.viewmodels.TransactionsViewModel
import kotlinx.coroutines.launch
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.util.Locale

class TransactionsFragment : Fragment(R.layout.fragment_transactions) {

    private var _binding: FragmentTransactionsBinding? = null
    private val binding get() = _binding!!

    private val vm: TransactionsViewModel by viewModels()

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        _binding = FragmentTransactionsBinding.bind(view)
        val adapter = TransactionsAdapter { t ->
            AlertDialog.Builder(requireContext())
                .setTitle("Delete transaction?")
                .setNegativeButton(android.R.string.cancel, null)
                .setPositiveButton("Delete") { _, _ ->
                    vm.delete(t.expenseId) { }
                }
                .show()
        }
        binding.recycler.layoutManager = LinearLayoutManager(requireContext())
        binding.recycler.adapter = adapter

        binding.refresh.setOnRefreshListener { vm.refresh() }
        binding.fab.setOnClickListener { showAddDialog() }

        binding.btnPrevMonth.setOnClickListener { vm.shiftMonth(-1) }
        binding.btnNextMonth.setOnClickListener {
            if (vm.period.value < YearMonth.now()) vm.shiftMonth(1)
        }
        val periodFmt = DateTimeFormatter.ofPattern("MMM yyyy", Locale.getDefault())

        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch {
                    vm.period.collect { ym ->
                        binding.textPeriod.text = ym.format(periodFmt)
                        binding.btnNextMonth.isEnabled = ym < YearMonth.now()
                    }
                }
                launch {
                    vm.items.collect { state ->
                    when (state) {
                        is LoadState.Loading -> binding.refresh.isRefreshing = true
                        is LoadState.Error -> {
                            binding.refresh.isRefreshing = false
                            Toast.makeText(requireContext(), state.message, Toast.LENGTH_SHORT).show()
                        }
                        is LoadState.Ready -> {
                            binding.refresh.isRefreshing = false
                            adapter.submitList(state.data)
                        }
                    }
                }
                }
            }
        }
        vm.refresh()
    }

    private fun showAddDialog() {
        val input = EditText(requireContext()).apply { hint = "Amount (₹)" }
        AlertDialog.Builder(requireContext())
            .setTitle("Quick expense")
            .setView(input)
            .setPositiveButton("Save") { _, _ ->
                val amt = input.text.toString().toDoubleOrNull()
                if (amt == null || amt <= 0) {
                    Toast.makeText(requireContext(), "Invalid amount", Toast.LENGTH_SHORT).show()
                    return@setPositiveButton
                }
                vm.addExpense(amt, "Manual entry") { vm.refresh() }
            }
            .setNegativeButton(android.R.string.cancel, null)
            .show()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
