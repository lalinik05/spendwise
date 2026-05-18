package com.spendwise.app.ui.groups

import android.os.Bundle
import android.view.LayoutInflater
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
import androidx.recyclerview.widget.ListAdapter
import androidx.recyclerview.widget.DiffUtil
import androidx.recyclerview.widget.RecyclerView
import com.spendwise.app.R
import com.spendwise.app.api.GroupDto
import com.spendwise.app.databinding.FragmentGroupsBinding
import com.spendwise.app.databinding.ItemGroupBinding
import com.spendwise.app.viewmodels.GroupsViewModel
import com.spendwise.app.viewmodels.LoadState
import kotlinx.coroutines.launch
import java.text.NumberFormat
import java.util.Locale

private val G_DIFF = object : DiffUtil.ItemCallback<GroupDto>() {
    override fun areItemsTheSame(a: GroupDto, b: GroupDto) = a.groupId == b.groupId
    override fun areContentsTheSame(a: GroupDto, b: GroupDto) = a == b
}

class GroupsFragment : Fragment(R.layout.fragment_groups) {

    private var _binding: FragmentGroupsBinding? = null
    private val binding get() = _binding!!

    private val vm: GroupsViewModel by viewModels()

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        _binding = FragmentGroupsBinding.bind(view)
        val adapter = GroupAdapter()
        binding.recycler.layoutManager = LinearLayoutManager(requireContext())
        binding.recycler.adapter = adapter

        binding.refresh.setOnRefreshListener { vm.refresh() }
        binding.fab.setOnClickListener {
            val input = EditText(requireContext()).apply { hint = "Group name" }
            AlertDialog.Builder(requireContext())
                .setTitle("Create group")
                .setView(input)
                .setPositiveButton("Create") { _, _ ->
                    val n = input.text.toString().trim()
                    if (n.isNotEmpty()) vm.create(n) { vm.refresh() }
                }
                .setNegativeButton(android.R.string.cancel, null)
                .show()
        }

        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                vm.groups.collect { state ->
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
        vm.refresh()
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }

    private class GroupAdapter : ListAdapter<GroupDto, GroupAdapter.VH>(G_DIFF) {
        override fun onCreateViewHolder(parent: android.view.ViewGroup, viewType: Int): VH {
            val b = ItemGroupBinding.inflate(LayoutInflater.from(parent.context), parent, false)
            return VH(b)
        }

        override fun onBindViewHolder(holder: VH, position: Int) {
            holder.bind(getItem(position))
        }

        class VH(private val binding: ItemGroupBinding) : RecyclerView.ViewHolder(binding.root) {
            fun bind(g: GroupDto) {
                binding.name.text = g.name
                val nf = NumberFormat.getCurrencyInstance(Locale.forLanguageTag("en-IN"))
                binding.meta.text = "${g.memberCount} members · Spent ${nf.format(g.totalSpent)} · You owe ${nf.format(g.youOwe)}"
            }
        }
    }
}
