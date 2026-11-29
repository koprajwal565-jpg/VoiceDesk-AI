import { useLocation } from 'react-router-dom'
import { AppointmentsPage } from './AppointmentsPage'
import { BusinessSettingsPage } from './BusinessSettingsPage'
import { CustomersPage } from './CustomersPage'
import { DashboardPage } from './DashboardPage'
import { KnowledgePage } from './KnowledgePage'
import { ReceptionistPage } from './ReceptionistPage'
import { VoiceReceptionistPage } from './VoiceReceptionistPage'
import { CallHistoryPage } from './CallHistoryPage'
import { HandoffsPage } from './HandoffsPage'

export function BusinessModulePage() {
  const section = useLocation().pathname.split('/')[2]
  switch (section) {
    case 'settings':
      return <BusinessSettingsPage />
    case 'receptionist':
      return <ReceptionistPage />
    case 'customers':
      return <CustomersPage />
    case 'appointments':
      return <AppointmentsPage />
    case 'knowledge':
      return <KnowledgePage />
    case 'live-calls':
      return <VoiceReceptionistPage />
    case 'call-history':
      return <CallHistoryPage />
    case 'handoffs':
      return <HandoffsPage />
    default:
      return <DashboardPage />
  }
}
