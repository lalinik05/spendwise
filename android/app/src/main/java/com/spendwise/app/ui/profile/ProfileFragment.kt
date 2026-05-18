package com.spendwise.app.ui.profile

import android.content.Intent
import android.os.Bundle
import android.view.View
import androidx.fragment.app.Fragment
import com.spendwise.app.R
import com.spendwise.app.SpendWiseApp
import com.spendwise.app.databinding.FragmentProfileBinding
import com.spendwise.app.ui.auth.AuthActivity

class ProfileFragment : Fragment(R.layout.fragment_profile) {

    private var _binding: FragmentProfileBinding? = null
    private val binding get() = _binding!!

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        _binding = FragmentProfileBinding.bind(view)
        val app = requireActivity().application as SpendWiseApp
        binding.email.text = app.tokenStore.userEmail().orEmpty()

        binding.logout.setOnClickListener {
            app.authRepository.logout()
            startActivity(Intent(requireContext(), AuthActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK))
            requireActivity().finish()
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
