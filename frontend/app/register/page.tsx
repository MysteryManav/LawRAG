'use client';

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { motion } from 'framer-motion';
import api from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import Link from 'next/link';
import { Lock, Mail, User } from 'lucide-react';

// ... imports
// (Note: Retaining previous imports but ensuring logical updates)

import { useRouter } from 'next/navigation'; // Add import
// ... other imports

export default function RegisterPage() {
  const { register, handleSubmit, formState: { errors } } = useForm();
  const { login, token, isLoading } = useAuth(); // Destructure token, isLoading
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  React.useEffect(() => {
    if (!isLoading && token) {
      router.push('/dashboard');
    }
  }, [isLoading, token, router]);

  const onSubmit = async (data: any) => {
    setLoading(true);
    setError('');
    try {
      // 1. Register
      await api.post('/api/v1/auth/register', {
        email: data.email,
        password: data.password,
        full_name: data.full_name,
        role: "user"
      });

      // 2. Auto Login
      try {
        const params = new URLSearchParams();
        params.append('username', data.email);
        params.append('password', data.password);

        const response = await api.post('/api/v1/auth/login/access-token', params, {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
          }
        });
        login(response.data.access_token);
      } catch (loginErr) {
        // If auto-login fails, redirect to login page
        console.warn("Auto-login failed, redirecting to login page...", loginErr);
        window.location.href = '/login';
      }
    } catch (err: any) {
      console.error("Registration Error:", err);
      // ... existing error handling for registration ...
      if (err.response) {
        // Handle FastAPI HTTP Exceptions
        const data = err.response.data;
        if (data.detail) {
           setError(typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail));
        } else {
           setError("Registration failed. Please check your inputs.");
        }
      } else {
        setError("Network error. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-900 text-white relative overflow-hidden">
        {/* ... Background ... */}
      <motion.div 
        // ... params ...
        className="w-full max-w-md p-8 bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl shadow-2xl z-10"
      >
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-green-400 to-blue-400">
            Join LawRAG
          </h1>
          <p className="text-gray-400 mt-2">Create your account</p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg text-sm text-center">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Full Name</label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 h-5 w-5" />
              <input 
                {...register('full_name', { required: "Full name is required" })}
                type="text" 
                className="w-full pl-10 pr-4 py-3 bg-gray-800/50 border border-gray-700 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none transition-all text-white placeholder-gray-500"
                placeholder="John Doe"
              />
            </div>
            {errors.full_name && <span className="text-xs text-red-400 mt-1">{errors.full_name.message as string}</span>}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 h-5 w-5" />
              <input 
                {...register('email', { 
                    required: "Email is required",
                    pattern: {
                        value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
                        message: "Invalid email address"
                    }
                })}
                type="email" 
                className="w-full pl-10 pr-4 py-3 bg-gray-800/50 border border-gray-700 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none transition-all text-white placeholder-gray-500"
                placeholder="john@example.com"
              />
            </div>
             {errors.email && <span className="text-xs text-red-400 mt-1">{errors.email.message as string}</span>}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Password</label>
             <div className="relative">
              <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 h-5 w-5" />
              <input 
                {...register('password', { 
                    required: "Password is required", 
                    minLength: { value: 8, message: "Password must be at least 8 characters" } 
                })}
                type="password" 
                className="w-full pl-10 pr-4 py-3 bg-gray-800/50 border border-gray-700 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none transition-all text-white placeholder-gray-500"
                placeholder="••••••••"
              />
            </div>
            {errors.password && <span className="text-xs text-red-400 mt-1">{errors.password.message as string}</span>}
          </div>

          <button 
            type="submit" 
            disabled={loading}
            className="w-full py-3 mt-2 bg-gradient-to-r from-green-600 to-blue-600 hover:from-green-500 hover:to-blue-500 text-white font-semibold rounded-lg shadow-lg hover:shadow-xl transition-all transform hover:-translate-y-0.5 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Creating Account...' : 'Sign Up'}
          </button>
        </form>

        <div className="mt-6 text-center text-sm text-gray-400">
          Already have an account?{' '}
          <Link href="/login" className="text-green-400 hover:text-green-300 transition-colors">
            Sign In
          </Link>
        </div>
      </motion.div>
    </div>
  );
}
