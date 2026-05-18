package com.spendwise.app.ui.analytics

import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import com.github.mikephil.charting.components.XAxis
import com.github.mikephil.charting.data.BarData
import com.github.mikephil.charting.data.BarDataSet
import com.github.mikephil.charting.data.BarEntry
import com.github.mikephil.charting.data.Entry
import com.github.mikephil.charting.data.LineData
import com.github.mikephil.charting.data.LineDataSet
import com.github.mikephil.charting.data.PieData
import com.github.mikephil.charting.data.PieDataSet
import com.github.mikephil.charting.data.PieEntry
import com.github.mikephil.charting.formatter.IndexAxisValueFormatter
import com.spendwise.app.R
import com.spendwise.app.databinding.FragmentAnalyticsBinding
import com.spendwise.app.viewmodels.AnalyticsViewModel
import com.spendwise.app.viewmodels.LoadState
import kotlinx.coroutines.launch
import java.text.NumberFormat
import java.time.YearMonth
import java.time.format.DateTimeFormatter
import java.util.Locale

class AnalyticsFragment : Fragment(R.layout.fragment_analytics) {

    private var _binding: FragmentAnalyticsBinding? = null
    private val binding get() = _binding!!

    private val vm: AnalyticsViewModel by viewModels()

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        _binding = FragmentAnalyticsBinding.bind(view)
        val nf = NumberFormat.getCurrencyInstance(Locale.forLanguageTag("en-IN"))
        val periodFmt = DateTimeFormatter.ofPattern("MMM yyyy", Locale.getDefault())
        val chartLabel = Color.parseColor("#94A3B8")

        binding.pieChart.description.isEnabled = false
        binding.barChart.description.isEnabled = false
        binding.lineYear.description.isEnabled = false
        binding.barChart.axisRight.isEnabled = false
        binding.barChart.xAxis.position = XAxis.XAxisPosition.BOTTOM
        binding.barChart.xAxis.setDrawGridLines(false)
        binding.barChart.xAxis.textColor = chartLabel
        binding.barChart.axisLeft.textColor = chartLabel
        binding.lineYear.axisRight.isEnabled = false
        binding.lineYear.xAxis.position = XAxis.XAxisPosition.BOTTOM
        binding.lineYear.xAxis.setDrawGridLines(false)
        binding.lineYear.xAxis.textColor = chartLabel
        binding.lineYear.axisLeft.textColor = chartLabel

        binding.btnPrevMonth.setOnClickListener { vm.shiftMonth(-1) }
        binding.btnNextMonth.setOnClickListener {
            if (vm.period.value < YearMonth.now()) vm.shiftMonth(1)
        }

        binding.refresh.setOnRefreshListener { vm.refresh() }

        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                launch {
                    vm.period.collect { ym ->
                        binding.textPeriod.text = ym.format(periodFmt)
                        binding.btnNextMonth.isEnabled = ym < YearMonth.now()
                    }
                }
                launch {
                    vm.dashboard.collect { state ->
                        when (state) {
                            is LoadState.Loading -> binding.refresh.isRefreshing = true
                            is LoadState.Error -> {
                                binding.refresh.isRefreshing = false
                                Toast.makeText(requireContext(), state.message, Toast.LENGTH_SHORT).show()
                            }
                            is LoadState.Ready -> {
                                binding.refresh.isRefreshing = false
                                val d = state.data
                                binding.textMonthIncome.text = nf.format(d.monthIncome)
                                binding.textMonthExpense.text = nf.format(d.monthExpense)
                                binding.textMonthBalance.text = nf.format(d.balance)
                                binding.textScore.text = d.financialScore.toString()

                                val pieLabels = d.pieLabels.orEmpty()
                                val pieVals = d.pieValues.orEmpty()
                                val pieEntries = pieLabels.mapIndexed { i, lbl ->
                                    PieEntry(pieVals.getOrElse(i) { 0.0 }.toFloat(), lbl)
                                }.filter { it.value > 0f }
                                if (pieEntries.isNotEmpty()) {
                                    val ds = PieDataSet(pieEntries, "")
                                    ds.colors = listOf(
                                        Color.parseColor("#2563EB"),
                                        Color.parseColor("#10B981"),
                                        Color.parseColor("#8B5CF6"),
                                        Color.parseColor("#F59E0B"),
                                        Color.parseColor("#EC4899"),
                                        Color.parseColor("#64748B"),
                                    )
                                    binding.pieChart.data = PieData(ds)
                                    binding.pieChart.setEntryLabelColor(chartLabel)
                                    binding.pieChart.animateY(800)
                                    binding.pieChart.invalidate()
                                }

                                val mb = d.monthlyBar
                                if (mb != null && mb.labels.isNotEmpty()) {
                                    val entries = mb.expense.mapIndexed { i, v -> BarEntry(i.toFloat(), v.toFloat()) }
                                    val set = BarDataSet(entries, "Expense").apply {
                                        color = Color.parseColor("#2563EB")
                                        valueTextColor = chartLabel
                                    }
                                    binding.barChart.xAxis.valueFormatter = IndexAxisValueFormatter(mb.labels)
                                    binding.barChart.data = BarData(set).apply { barWidth = 0.5f }
                                    binding.barChart.animateY(900)
                                    binding.barChart.invalidate()
                                }

                                val yl = d.yearlyLine
                                if (yl != null && yl.labels.isNotEmpty() && yl.amounts.isNotEmpty()) {
                                    val entries = yl.amounts.mapIndexed { i, v -> Entry(i.toFloat(), v.toFloat()) }
                                    val lineSet = LineDataSet(entries, "Expense").apply {
                                        color = Color.parseColor("#38BDF8")
                                        lineWidth = 2.2f
                                        setDrawCircles(true)
                                        circleRadius = 3f
                                        setDrawValues(false)
                                        mode = LineDataSet.Mode.CUBIC_BEZIER
                                    }
                                    binding.lineYear.xAxis.valueFormatter = IndexAxisValueFormatter(yl.labels)
                                    binding.lineYear.data = LineData(lineSet)
                                    binding.lineYear.animateX(800)
                                    binding.lineYear.invalidate()
                                }

                                val tm = d.topMerchants.orEmpty()
                                val notes = d.notifications.orEmpty().take(3)
                                val merchantBlock = if (tm.isEmpty()) {
                                    "—"
                                } else {
                                    tm.joinToString("\n") { m -> "• ${m.name}   ${nf.format(m.amount)}" }
                                }
                                val insightBlock = if (notes.isEmpty()) {
                                    ""
                                } else {
                                    "\n\n" + notes.joinToString("\n") { n -> "◆ ${n.text}" }
                                }
                                binding.textTopMerchants.text = merchantBlock + insightBlock
                            }
                        }
                    }
                }
            }
        }
        vm.refresh()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
