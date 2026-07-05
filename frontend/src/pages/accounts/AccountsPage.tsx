import { useState } from 'react'
import { Plus, Wallet, Building, CreditCard, Banknote, Landmark } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { AccountForm } from './AccountForm.tsx'
import type { Account, AccountType } from '@/types/account.ts'
import type { LucideIcon } from 'lucide-react'

const accountIcons: Record<AccountType, LucideIcon> = {
  savings: Landmark,
  checking: Building,
  credit_card: CreditCard,
  cash: Banknote,
  investment: Wallet,
  loan: CreditCard,
  wallet: Wallet,
  other: Wallet,
}

const accountColors: Record<AccountType, string> = {
  savings: 'bg-blue-50 text-blue-600',
  checking: 'bg-green-50 text-green-600',
  credit_card: 'bg-purple-50 text-purple-600',
  cash: 'bg-yellow-50 text-yellow-600',
  investment: 'bg-indigo-50 text-indigo-600',
  loan: 'bg-red-50 text-red-600',
  wallet: 'bg-cyan-50 text-cyan-600',
  other: 'bg-gray-50 text-gray-600',
}

function AccountCard({ account }: { account: Account }) {
  const navigate = useNavigate()
  const Icon = accountIcons[account.account_type] ?? Wallet

  return (
    <div
      onClick={() => navigate(`/accounts/${account.id}`)}
      className="cursor-pointer rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition-all hover:shadow-md hover:border-gray-300"
    >
      <div className="flex items-start justify-between mb-4">
        <div className={`rounded-lg p-2.5 ${accountColors[account.account_type]}`}>
          <Icon className="h-5 w-5" />
        </div>
        {!account.is_active && <Badge variant="danger">Inactive</Badge>}
      </div>
      <h3 className="font-semibold text-gray-900">{account.name}</h3>
      <p className="text-xs text-gray-500 capitalize mt-0.5">{account.account_type.replaceAll('_', ' ')}</p>
      {account.institution_name && <p className="text-xs text-gray-400 mt-0.5">{account.institution_name}</p>}
      <div className="mt-4">
        <CurrencyDisplay amount={account.balance} size="lg" colorize />
      </div>
    </div>
  )
}

export function AccountsPage() {
  const { data, isLoading } = useAccounts({ page_size: 100 })
  const [modalOpen, setModalOpen] = useState(false)

  const accounts = data?.results ?? []

  const totalBalance = accounts.reduce((sum, a) => sum + parseFloat(a.balance), 0)

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Accounts</h1>
          <p className="page-description">
            {accounts.length} accounts &middot; Total balance: <CurrencyDisplay amount={totalBalance} size="sm" />
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          Add Account
        </Button>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-[180px] rounded-xl" />)}
        </div>
      ) : accounts.length === 0 ? (
        <EmptyState
          icon={<Wallet className="h-12 w-12" />}
          title="No accounts yet"
          description="Add your bank accounts, credit cards, and wallets to start tracking"
          action={<Button onClick={() => setModalOpen(true)}>Add Your First Account</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {accounts.map((account) => (
            <AccountCard key={account.id} account={account} />
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        onOpenChange={setModalOpen}
        title="Add Account"
        description="Create a new financial account"
      >
        <AccountForm
          onSuccess={() => setModalOpen(false)}
          onCancel={() => setModalOpen(false)}
        />
      </Modal>
    </div>
  )
}
