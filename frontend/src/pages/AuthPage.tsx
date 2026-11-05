import { zodResolver } from '@hookform/resolvers/zod'
import { ArrowLeft, AudioLines, Eye, EyeOff, LockKeyhole, Mail, UserRound } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { z } from 'zod'
import { authApi, ApiError } from '../services/api'
import { useAuth } from '../contexts/useAuth'

type AuthMode = 'login' | 'signup' | 'forgot' | 'reset'

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Enter your password'),
})
const signupSchema = z.object({
  full_name: z.string().trim().min(2, 'Enter your name'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(12, 'Use at least 12 characters'),
  business_name: z.string().trim().min(2, 'Enter your business name'),
  industry: z.string().min(1, 'Choose an industry'),
})
const emailSchema = z.object({ email: z.string().email('Enter a valid email address') })
const resetSchema = z.object({
  password: z.string().min(12, 'Use at least 12 characters'),
  confirm_password: z.string(),
}).refine((value) => value.password === value.confirm_password, {
  path: ['confirm_password'],
  message: 'Passwords do not match',
})

const fieldClass = (invalid: boolean) => invalid ? 'form-field invalid' : 'form-field'

export function AuthPage({ mode }: { mode: AuthMode }) {
  const { signIn, signUp } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const [showPassword, setShowPassword] = useState(false)
  const [serverError, setServerError] = useState('')
  const [notice, setNotice] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const loginForm = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) })
  const signupForm = useForm<z.infer<typeof signupSchema>>({ resolver: zodResolver(signupSchema) })
  const emailForm = useForm<z.infer<typeof emailSchema>>({ resolver: zodResolver(emailSchema) })
  const resetForm = useForm<z.infer<typeof resetSchema>>({ resolver: zodResolver(resetSchema) })

  const handleError = (error: unknown) => {
    setServerError(error instanceof ApiError ? error.message : 'Unable to reach VoiceDesk AI. Check the API connection and try again.')
  }

  const onLogin = loginForm.handleSubmit(async (values) => {
    setSubmitting(true)
    setServerError('')
    try {
      await signIn(values.email, values.password)
      const state = location.state as { from?: string } | null
      navigate(state?.from ?? '/app', { replace: true })
    } catch (error) {
      handleError(error)
    } finally {
      setSubmitting(false)
    }
  })

  const onSignup = signupForm.handleSubmit(async (values) => {
    setSubmitting(true)
    setServerError('')
    try {
      await signUp(values)
      navigate('/app', { replace: true })
    } catch (error) {
      handleError(error)
    } finally {
      setSubmitting(false)
    }
  })

  const onForgot = emailForm.handleSubmit(async ({ email }) => {
    setSubmitting(true)
    setServerError('')
    try {
      const response = await authApi.forgotPassword(email)
      setNotice(response.message)
    } catch (error) {
      handleError(error)
    } finally {
      setSubmitting(false)
    }
  })

  const onReset = resetForm.handleSubmit(async ({ password }) => {
    const token = searchParams.get('token')
    if (!token) {
      setServerError('This reset link is incomplete. Request a new one.')
      return
    }
    setSubmitting(true)
    setServerError('')
    try {
      const response = await authApi.resetPassword(token, password)
      setNotice(response.message)
      resetForm.reset()
    } catch (error) {
      handleError(error)
    } finally {
      setSubmitting(false)
    }
  })

  const titles = {
    login: { eyebrow: 'Welcome back', title: 'Sign in to your workspace', text: 'Pick up where you left off.' },
    signup: { eyebrow: 'Start with a hello', title: 'Create your workspace', text: 'Set up your account and business profile.' },
    forgot: { eyebrow: 'Account recovery', title: 'Reset your password', text: 'We’ll send a secure reset link to your inbox.' },
    reset: { eyebrow: 'Account recovery', title: 'Choose a new password', text: 'Create a strong password for your account.' },
  }[mode]

  return (
    <main className="auth-page">
      <div className="auth-brand-row">
        <Link className="brand" to="/"><span className="brand-mark"><AudioLines size={19} /></span><span>voicedesk<span className="brand-ai">.ai</span></span></Link>
        <Link to="/" className="auth-back"><ArrowLeft size={16} /> Back to home</Link>
      </div>
      <div className="auth-layout">
        <aside className="auth-aside">
          <div className="auth-aside-content">
            <span className="auth-aside-icon"><LockKeyhole size={21} /></span>
            <h2>A warmer welcome for every customer.</h2>
            <p>Build your business workspace and shape a receptionist that understands how your team works.</p>
            <div className="auth-aside-note"><span className="note-check">✓</span> Business details stay tied to your workspace</div>
          </div>
          <div className="auth-aside-footer">VoiceDesk AI <span>·</span> Business workspace</div>
        </aside>
        <section className="auth-card">
          <span className="auth-eyebrow">{titles.eyebrow}</span>
          <h1>{titles.title}</h1>
          <p className="auth-intro">{titles.text}</p>
          {serverError && <div role="alert" className="form-alert error-alert">{serverError}</div>}
          {notice && <div role="status" className="form-alert success-alert">{notice}</div>}

          {mode === 'login' && (
            <form onSubmit={onLogin} className="auth-form">
              <label className={fieldClass(!!loginForm.formState.errors.email)}>Email address
                <span className="input-wrap"><Mail size={17} /><input type="email" autoComplete="email" placeholder="you@company.com" {...loginForm.register('email')} /></span>
                {loginForm.formState.errors.email && <small>{loginForm.formState.errors.email.message}</small>}
              </label>
              <label className={fieldClass(!!loginForm.formState.errors.password)}>Password
                <span className="input-wrap"><LockKeyhole size={17} /><input type={showPassword ? 'text' : 'password'} autoComplete="current-password" placeholder="Your password" {...loginForm.register('password')} /><button type="button" className="show-password" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></span>
                {loginForm.formState.errors.password && <small>{loginForm.formState.errors.password.message}</small>}
              </label>
              <div className="form-inline"><span>Secure sign-in</span><Link to="/forgot-password">Forgot password?</Link></div>
              <button className="button button-dark form-submit" type="submit" disabled={submitting}>{submitting ? 'Signing in…' : 'Sign in'}</button>
              <p className="auth-switch">New to VoiceDesk AI? <Link to="/signup">Create an account</Link></p>
            </form>
          )}

          {mode === 'signup' && (
            <form onSubmit={onSignup} className="auth-form">
              <div className="form-row">
                <label className={fieldClass(!!signupForm.formState.errors.full_name)}>Your name
                  <span className="input-wrap"><UserRound size={17} /><input autoComplete="name" placeholder="Jordan Lee" {...signupForm.register('full_name')} /></span>
                  {signupForm.formState.errors.full_name && <small>{signupForm.formState.errors.full_name.message}</small>}
                </label>
                <label className={fieldClass(!!signupForm.formState.errors.business_name)}>Business name
                  <span className="input-wrap"><input placeholder="Northside Clinic" {...signupForm.register('business_name')} /></span>
                  {signupForm.formState.errors.business_name && <small>{signupForm.formState.errors.business_name.message}</small>}
                </label>
              </div>
              <label className={fieldClass(!!signupForm.formState.errors.email)}>Work email
                <span className="input-wrap"><Mail size={17} /><input type="email" autoComplete="email" placeholder="you@company.com" {...signupForm.register('email')} /></span>
                {signupForm.formState.errors.email && <small>{signupForm.formState.errors.email.message}</small>}
              </label>
              <label className={fieldClass(!!signupForm.formState.errors.industry)}>Industry
                <span className="input-wrap select-wrap"><select defaultValue="" {...signupForm.register('industry')}><option value="" disabled>Select your industry</option><option value="Healthcare">Healthcare</option><option value="Hospitality">Hospitality</option><option value="Restaurant">Restaurant</option><option value="Education">Education</option><option value="Professional services">Professional services</option><option value="Other">Other</option></select></span>
                {signupForm.formState.errors.industry && <small>{signupForm.formState.errors.industry.message}</small>}
              </label>
              <label className={fieldClass(!!signupForm.formState.errors.password)}>Password
                <span className="input-wrap"><LockKeyhole size={17} /><input type={showPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="At least 12 characters" {...signupForm.register('password')} /><button type="button" className="show-password" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></span>
                {signupForm.formState.errors.password && <small>{signupForm.formState.errors.password.message}</small>}
              </label>
              <p className="password-hint">Use 12 or more characters. A longer passphrase is easier to remember.</p>
              <button className="button button-dark form-submit" type="submit" disabled={submitting}>{submitting ? 'Creating workspace…' : 'Create account'}</button>
              <p className="terms-note">By continuing, you agree to use this development product responsibly. Billing is not enabled.</p>
              <p className="auth-switch">Already have an account? <Link to="/login">Sign in</Link></p>
            </form>
          )}

          {mode === 'forgot' && (
            <form onSubmit={onForgot} className="auth-form">
              <label className={fieldClass(!!emailForm.formState.errors.email)}>Email address
                <span className="input-wrap"><Mail size={17} /><input type="email" autoComplete="email" placeholder="you@company.com" {...emailForm.register('email')} /></span>
                {emailForm.formState.errors.email && <small>{emailForm.formState.errors.email.message}</small>}
              </label>
              <button className="button button-dark form-submit" type="submit" disabled={submitting}>{submitting ? 'Sending…' : 'Send reset link'}</button>
              <p className="auth-switch"><Link to="/login">Return to sign in</Link></p>
            </form>
          )}

          {mode === 'reset' && (
            <form onSubmit={onReset} className="auth-form">
              <label className={fieldClass(!!resetForm.formState.errors.password)}>New password
                <span className="input-wrap"><LockKeyhole size={17} /><input type={showPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="At least 12 characters" {...resetForm.register('password')} /><button type="button" className="show-password" aria-label={showPassword ? 'Hide passwords' : 'Show passwords'} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></span>
                {resetForm.formState.errors.password && <small>{resetForm.formState.errors.password.message}</small>}
              </label>
              <label className={fieldClass(!!resetForm.formState.errors.confirm_password)}>Confirm password
                <span className="input-wrap"><LockKeyhole size={17} /><input type={showPassword ? 'text' : 'password'} autoComplete="new-password" placeholder="Enter it again" {...resetForm.register('confirm_password')} /></span>
                {resetForm.formState.errors.confirm_password && <small>{resetForm.formState.errors.confirm_password.message}</small>}
              </label>
              <button className="button button-dark form-submit" type="submit" disabled={submitting}>{submitting ? 'Updating…' : 'Update password'}</button>
              {notice && <p className="auth-switch"><Link to="/login">Continue to sign in</Link></p>}
            </form>
          )}
        </section>
      </div>
    </main>
  )
}
