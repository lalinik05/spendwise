package com.spendwise.app.ui.home

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.spendwise.app.R
import com.spendwise.app.databinding.FragmentHomeBinding
import com.spendwise.app.utils.SmsReader
import com.spendwise.app.viewmodels.HomeViewModel
import com.spendwise.app.viewmodels.LoadState
import kotlinx.coroutines.launch
import java.text.NumberFormat
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.util.Locale

class HomeFragment : Fragment(R.layout.fragment_home) {

    private var _binding: FragmentHomeBinding? = null
    private val binding get() = _binding!!

    private val vm: HomeViewModel by viewModels()

    private val smsPerm =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->

            if (ok) {
                doSmsSync()
            } else {
                Toast.makeText(
                    requireContext(),
                    "SMS permission needed for auto-detect",
                    Toast.LENGTH_LONG
                ).show()
            }
        }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {

        super.onViewCreated(view, savedInstanceState)

        _binding = FragmentHomeBinding.bind(view)

        val app = requireActivity().application
        val name =
            (app as com.spendwise.app.SpendWiseApp)
                .tokenStore
                .userName()
                .orEmpty()

        binding.welcome.text =
            getString(R.string.welcome_back) +
                    if (name.isNotEmpty()) ", $name" else ""

        binding.refresh.setOnRefreshListener {
            vm.refresh()
        }

        binding.btnPrevMonth.setOnClickListener {
            vm.shiftMonth(-1)
        }

        binding.btnNextMonth.setOnClickListener {

            if (vm.period.value < YearMonth.now()) {
                vm.shiftMonth(1)
            }
        }

        binding.btnSmsSync.setOnClickListener {

            if (
                ContextCompat.checkSelfPermission(
                    requireContext(),
                    Manifest.permission.READ_SMS
                ) == PackageManager.PERMISSION_GRANTED
            ) {

                doSmsSync()

            } else {

                smsPerm.launch(Manifest.permission.READ_SMS)
            }
        }

        val periodFmt =
            DateTimeFormatter.ofPattern(
                "MMM yyyy",
                Locale.getDefault()
            )

        viewLifecycleOwner.lifecycleScope.launch {

            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {

                launch {

                    vm.period.collect { ym ->

                        binding.textPeriod.text =
                            ym.format(periodFmt)

                        binding.btnNextMonth.isEnabled =
                            ym < YearMonth.now()
                    }
                }

                launch {

                    vm.dashboard.collect { state ->

                        when (state) {

                            is LoadState.Loading -> {

                                binding.shimmer.visibility = View.VISIBLE
                                binding.shimmer.startShimmer()

                                binding.content.visibility = View.GONE
                            }

                            is LoadState.Error -> {

                                binding.shimmer.stopShimmer()
                                binding.shimmer.visibility = View.GONE

                                binding.content.visibility = View.VISIBLE

                                binding.refresh.isRefreshing = false

                                Toast.makeText(
                                    requireContext(),
                                    state.message,
                                    Toast.LENGTH_SHORT
                                ).show()
                            }

                            is LoadState.Ready -> {

                                binding.shimmer.stopShimmer()
                                binding.shimmer.visibility = View.GONE

                                binding.content.visibility = View.VISIBLE

                                binding.refresh.isRefreshing = false

                                val d = state.data

                                val nf =
                                    NumberFormat.getCurrencyInstance(
                                        Locale.forLanguageTag("en-IN")
                                    )

                                binding.balance.text =
                                    nf.format(d.balance)

                                binding.monthExpense.text =
                                    nf.format(d.monthExpense)

                                binding.monthIncome.text =
                                    nf.format(d.monthIncome)

                                binding.scoreProgress.progress =
                                    d.financialScore

                                binding.scoreText.text =
                                    "${d.financialScore} / 100"
                            }
                        }
                    }
                }
            }
        }

        vm.refresh()
    }

    private fun doSmsSync() {

        val bodies =
            SmsReader.recentFinancialBodies(requireContext())

        if (bodies.isEmpty()) {

            Toast.makeText(
                requireContext(),
                "No financial SMS found in inbox",
                Toast.LENGTH_SHORT
            ).show()

            return
        }

        viewLifecycleOwner.lifecycleScope.launch {

            try {

                val repo =
                    (requireActivity().application as com.spendwise.app.SpendWiseApp)
                        .financeRepository

                val n = repo.syncSms(bodies)

                binding.smsStatus.text =
                    "Synced ${bodies.size} messages → $n new auto transactions."

                vm.refresh()

                Toast.makeText(
                    requireContext(),
                    "SMS sync complete",
                    Toast.LENGTH_SHORT
                ).show()

            } catch (e: Exception) {

                Toast.makeText(
                    requireContext(),
                    e.message ?: "Sync failed",
                    Toast.LENGTH_LONG
                ).show()
            }
        }
    }

    override fun onDestroyView() {

        super.onDestroyView()

        _binding = null
    }
}
