import { Navigate, Route, Routes } from 'react-router'

import { AgentWorkspace } from '@/screens/AgentWorkspace'
import { Approvals } from '@/screens/Approvals'
import { Brain } from '@/screens/Brain'
import { DesignSystem } from '@/screens/DesignSystem'
import { MissionControl } from '@/screens/MissionControl'
import { Room } from '@/screens/Room'
import { Settings } from '@/screens/Settings'
import { AppShell } from '@/shell/AppShell'

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<MissionControl />} />
        {/* There is no list of all Agents yet, so "Agents" opens the first one at work. */}
        <Route path="agents" element={<Navigate to="/agents/frank" replace />} />
        <Route path="agents/:agentId" element={<AgentWorkspace />} />
        <Route path="rooms" element={<Room />} />
        <Route path="rooms/:roomId" element={<Room />} />
        <Route path="approvals" element={<Approvals />} />
        <Route path="brain" element={<Brain />} />
        <Route path="settings" element={<Settings />} />
        <Route path="design-system" element={<DesignSystem />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
