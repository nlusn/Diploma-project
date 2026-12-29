// EquipScan mobile app: photo → backend → machine card or "machine not recognised" (README 7.4).
// First stage: the Expo project runs on a phone and shows a start screen.
import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View } from 'react-native';

export default function App() {
  return (
    <View style={s.screen}>
      <StatusBar style="light" />
      <Text style={s.title}>EquipScan</Text>
    </View>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#24282d', alignItems: 'center', justifyContent: 'center' },
  title: { color: '#ffffff', fontSize: 28, fontWeight: '700', letterSpacing: 1 },
});
