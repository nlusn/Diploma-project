// Shared look and building blocks, following the Figma prototype (docs/design).
import { ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

export const colors = {
  page: '#f4f2ec',
  dark: '#24282d',
  dark2: '#3a3e44',
  ink: '#121212',
  muted: '#5d636a',
  white: '#ffffff',
  soft: '#b9bdc2',
  demo: '#f2a65a',
};

export function Button({ title, onPress, primary }: { title: string; onPress: () => void; primary?: boolean }) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.button, primary && styles.primary, pressed && { opacity: 0.75 }]}
    >
      <Text style={[styles.buttonText, primary && { color: colors.white }]}>{title}</Text>
    </Pressable>
  );
}

export function Steps({ items }: { items: string[] }) {
  return (
    <View style={{ gap: 12, marginVertical: 8 }}>
      {items.map((text, i) => (
        <View key={i} style={styles.step}>
          <View style={styles.stepNumber}>
            <Text style={styles.stepNumberText}>{i + 1}</Text>
          </View>
          <Text style={styles.stepText}>{text}</Text>
        </View>
      ))}
    </View>
  );
}

export function Sheet({ children }: { children: ReactNode }) {
  return <View style={styles.sheet}>{children}</View>;
}

export const styles = StyleSheet.create({
  button: {
    borderWidth: 2,
    borderColor: colors.ink,
    borderRadius: 16,
    paddingVertical: 15,
    alignItems: 'center',
    backgroundColor: colors.white,
    marginTop: 10,
  },
  primary: { backgroundColor: colors.ink },
  buttonText: { fontSize: 18, color: colors.ink, fontWeight: '500' },
  step: { flexDirection: 'row', gap: 14, alignItems: 'flex-start' },
  stepNumber: {
    width: 34,
    height: 34,
    borderRadius: 17,
    borderWidth: 2,
    borderColor: colors.ink,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepNumberText: { fontWeight: '700', fontSize: 15, color: colors.ink },
  stepText: { flex: 1, fontSize: 17, lineHeight: 24, color: colors.ink, paddingTop: 4 },
  sheet: {
    position: 'absolute',
    left: 14,
    right: 14,
    bottom: 14,
    backgroundColor: colors.white,
    borderRadius: 28,
    padding: 22,
    shadowColor: '#000',
    shadowOpacity: 0.35,
    shadowRadius: 20,
    elevation: 12,
  },
  status: { color: colors.muted, fontSize: 16 },
  title: { fontSize: 30, fontWeight: '700', color: colors.ink, marginTop: 8, marginBottom: 8 },
  body: { fontSize: 17, lineHeight: 24, color: colors.muted, marginBottom: 12 },
  meta: { fontSize: 13, color: colors.muted, textAlign: 'center', marginTop: 12 },
});
