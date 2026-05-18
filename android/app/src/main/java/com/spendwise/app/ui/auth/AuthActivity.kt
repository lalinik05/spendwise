package com.spendwise.app.ui.auth

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.spendwise.app.databinding.ActivityAuthBinding
import com.spendwise.app.ui.MainActivity
import com.spendwise.app.SpendWiseApp
import kotlinx.coroutines.launch

class AuthActivity : AppCompatActivity() {

    private lateinit var binding: ActivityAuthBinding
    private var registerMode = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityAuthBinding.inflate(layoutInflater)
        setContentView(binding.root)

        val app = application as SpendWiseApp
        if (app.tokenStore.token() != null) {
            goMain()
            return
        }

        binding.toggleMode.setOnClickListener {
            registerMode = !registerMode
            binding.nameLayout.visibility = if (registerMode) View.VISIBLE else View.GONE
            binding.toggleMode.text = if (registerMode) "Have an account? Sign in" else "New here? Create account"
            binding.primaryBtn.text = if (registerMode) "Create account" else "Sign in"
        }

        binding.primaryBtn.setOnClickListener {
            val email = binding.email.text?.toString()?.trim().orEmpty()
            val pass = binding.password.text?.toString().orEmpty()
            val name = binding.name.text?.toString()?.trim().orEmpty()
            if (email.isEmpty() || pass.length < 6) {
                Toast.makeText(this, "Valid email and 6+ char password required", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }
            binding.progress.visibility = View.VISIBLE
            lifecycleScope.launch {
                val res = if (registerMode) {
                    if (name.isEmpty()) {
                        Toast.makeText(this@AuthActivity, "Name required", Toast.LENGTH_SHORT).show()
                        binding.progress.visibility = View.GONE
                        return@launch
                    }
                    app.authRepository.register(name, email, pass)
                } else {
                    app.authRepository.login(email, pass)
                }
                binding.progress.visibility = View.GONE
                res.onSuccess { goMain() }
                    .onFailure { e ->
                        Toast.makeText(this@AuthActivity, e.message ?: "Auth failed", Toast.LENGTH_LONG).show()
                    }
            }
        }
    }

    private fun goMain() {
        startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP))
        finish()
    }
}
