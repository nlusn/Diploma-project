// EquipScan mobile app: photo → backend → machine card or "machine not recognised" (README 7.4).
// First stage: the project runs on a phone and shows the start screen; the scan screen follows.
import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { colors } from './src/ui';

export default function App() {
  return (
    <SafeAreaProvider>
      <StatusBar style="light" />
      <View style={s.screen}>
        <Text style={s.title}>EquipScan</Text>
        <Text style={s.text}>Point the camera at a gym machine.</Text>
      </View>
    </SafeAreaProvider>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.dark, alignItems: 'center', justifyContent: 'center', gap: 12 },
  title: { color: colors.white, fontSize: 28, fontWeight: '700', letterSpacing: 1 },
  text: { color: colors.white, fontSize: 16 },
});
