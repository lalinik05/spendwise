package com.spendwise.app.adapters

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.core.content.ContextCompat
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.ListAdapter
import androidx.recyclerview.widget.RecyclerView
import com.spendwise.app.R
import com.spendwise.app.api.TransactionDto
import com.spendwise.app.databinding.ItemTransactionBinding
import java.text.NumberFormat
import java.util.Locale

private val TX_DIFF = object : DiffUtil.ItemCallback<TransactionDto>() {
    override fun areItemsTheSame(a: TransactionDto, b: TransactionDto) = a.expenseId == b.expenseId
    override fun areContentsTheSame(a: TransactionDto, b: TransactionDto) = a == b
}

class TransactionsAdapter(
    private val onLongPressDelete: (TransactionDto) -> Unit,
) : ListAdapter<TransactionDto, TransactionsAdapter.VH>(TX_DIFF) {

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): VH {
        val binding = ItemTransactionBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return VH(binding)
    }

    override fun onBindViewHolder(holder: VH, position: Int) {
        holder.bind(getItem(position))
    }

    inner class VH(private val binding: ItemTransactionBinding) : RecyclerView.ViewHolder(binding.root) {
        fun bind(t: TransactionDto) {
            val nf = NumberFormat.getCurrencyInstance(Locale.forLanguageTag("en-IN"))
            val amt = nf.format(t.amount)
            binding.amount.text = if (t.transactionType == "income") "+ $amt" else "− $amt"
            val color = ContextCompat.getColor(
                binding.root.context,
                if (t.transactionType == "income") R.color.sw_accent else R.color.sw_expense,
            )
            binding.amount.setTextColor(color)
            binding.title.text = "${t.category ?: "Other"} · ${t.description?.take(40) ?: "—"}"
            val src = if (t.source == "auto") "Auto" else "Manual"
            binding.sub.text = "${t.transactionDate} · $src"
            binding.root.setOnLongClickListener {
                onLongPressDelete(t)
                true
            }
        }
    }
}
