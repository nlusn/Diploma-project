// EquipScan mobile app: photo → backend → machine card or "machine not recognised" (README 7.4).
import { StatusBar } from 'expo-status-bar';
import { useState } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { defaultApiUrl } from './src/api';
import { ScanScreen } from './src/ScanScreen';

export default function App() {
  const [apiUrl, setApiUrl] = useState(defaultApiUrl);

  return (
    <SafeAreaProvider>
      <StatusBar style="light" />
      {/* the detail screen and the machine list come in the next stages */}
      <ScanScreen active apiUrl={apiUrl} setApiUrl={setApiUrl} onShowDetail={() => {}} onShowList={() => {}} />
    </SafeAreaProvider>
  );
}
