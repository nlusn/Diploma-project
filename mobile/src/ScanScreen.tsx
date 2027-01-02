// Scan screen (prototype screen 1): live camera, gallery, and sending the photo to the backend.
import { CameraView, useCameraPermissions } from 'expo-camera';
import * as ImagePicker from 'expo-image-picker';
import { useRef, useState } from 'react';
import { ActivityIndicator, Alert, Image, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ApiError, ApiErrorKind, MachineCard, recognize, RecognizeResult } from './api';
import { Button, colors, Sheet, styles as ui } from './ui';

type State =
  | { kind: 'idle' }
  | { kind: 'busy' }
  | { kind: 'result'; result: RecognizeResult }
  | { kind: 'error'; error: ApiErrorKind; detail?: string };

type Props = {
  /** false while another screen is on top: the camera is switched off to save battery */
  active: boolean;
  apiUrl: string;
  setApiUrl: (url: string) => void;
  onShowDetail: (card: MachineCard, photoUri: string | null) => void;
  onShowList: () => void;
};

export function ScanScreen({ active, apiUrl, setApiUrl, onShowDetail, onShowList }: Props) {
  const insets = useSafeAreaInsets();
  const [state, setState] = useState<State>({ kind: 'idle' });
  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const [editingUrl, setEditingUrl] = useState(false);
  const [permission, requestPermission] = useCameraPermissions();
  const [cameraReady, setCameraReady] = useState(false);
  const camera = useRef<CameraView>(null);

  // the shutter takes the picture straight from the live preview
  async function shoot() {
    if (!permission?.granted) {
      const answer = await requestPermission();
      if (!answer.granted) return Alert.alert('Permission needed', 'Allow access to the camera in Settings.');
      return; // the preview starts now; the next tap takes the picture
    }
    if (!camera.current || !cameraReady) return;
    try {
      // quality 0.7 keeps a phone photo well under the 5 MB limit (main flow: "Compress photo", README 7.4)
      const picture = await camera.current.takePictureAsync({ quality: 0.7, shutterSound: false });
      if (picture) await send({ uri: picture.uri, mimeType: 'image/jpeg' });
    } catch (e) {
      setState({ kind: 'error', error: 'invalid', detail: `Camera: ${e instanceof Error ? e.message : String(e)}` });
    }
  }

  async function pickFromGallery() {
    const answer = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!answer.granted) return Alert.alert('Permission needed', 'Allow access to the photos in Settings.');
    const picked = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.7 });
    if (picked.canceled || !picked.assets[0]) return;
    await send(picked.assets[0]);
  }

  async function send(asset: { uri: string; mimeType?: string }) {
    setPhotoUri(asset.uri);
    setCameraReady(false); // the preview is unmounted while the photo shows; it reports ready again after
    if (!apiUrl) return setState({ kind: 'error', error: 'connection', detail: 'No server address set' });
    setState({ kind: 'busy' });
    try {
      setState({ kind: 'result', result: await recognize(apiUrl, asset) });
    } catch (e) {
      setState({ kind: 'error', error: e instanceof ApiError ? e.kind : 'server', detail: e instanceof Error ? e.message : String(e) });
    }
  }

  function reset() {
    setState({ kind: 'idle' });
    setPhotoUri(null);
  }

  const showControls = state.kind === 'idle' || state.kind === 'busy';

  return (
    <View style={s.screen}>
      {photoUri ? (
        <Image source={{ uri: photoUri }} style={s.photo} />
      ) : permission?.granted ? (
        <CameraView
          ref={camera}
          style={s.camera}
          facing="back"
          active={active}
          animateShutter
          onCameraReady={() => setCameraReady(true)}
          onMountError={(e) => setState({ kind: 'error', error: 'invalid', detail: `Camera: ${e.message}` })}
        />
      ) : (
        permission && (
          <View style={s.noCamera}>
            <Text style={s.noCameraText}>EquipScan needs the camera to see the machine.</Text>
            <Button primary title="Allow camera" onPress={requestPermission} />
          </View>
        )
      )}

      <View style={[s.topBar, { paddingTop: insets.top + 12 }]}>
        <Pressable accessibilityLabel="All machines" onPress={onShowList} style={s.round}>
          <Text style={s.menuIcon}>☰</Text>
        </Pressable>
        <View style={s.pill}>
          <Text style={s.pillText}>EquipScan</Text>
        </View>
        <View style={{ width: 48 }} />
      </View>

      <View style={[s.frame, { top: insets.top + 110 }]} pointerEvents="none">
        {(['tl', 'tr', 'bl', 'br'] as const).map((c) => (
          <View
            key={c}
            style={[
              s.corner,
              s[c],
              state.kind === 'result' && state.result.status === 'unknown' && { borderColor: colors.soft, opacity: 0.8 },
            ]}
          />
        ))}
      </View>

      {showControls && (
        <View style={[s.controls, { paddingBottom: insets.bottom + 18 }]}>
          <View style={s.hint}>
            {state.kind === 'busy' && <ActivityIndicator color={colors.white} />}
            <Text style={s.hintText}>{state.kind === 'busy' ? 'Recognising…' : 'Point the camera at a machine'}</Text>
          </View>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Take a photo"
            disabled={state.kind === 'busy' || (!!permission?.granted && !cameraReady)}
            onPress={shoot}
            style={({ pressed }) => [s.shutter, pressed && { opacity: 0.8 }]}
          >
            <Text style={s.shutterIcon}>⌖</Text>
          </Pressable>
          <View style={s.row}>
            <Pressable disabled={state.kind === 'busy'} onPress={pickFromGallery} style={s.link}>
              <Text style={s.linkText}>Choose from gallery</Text>
            </Pressable>
            <Pressable onPress={onShowList} style={s.link}>
              <Text style={s.linkText}>Pick from list</Text>
            </Pressable>
          </View>
          {editingUrl ? (
            <TextInput
              style={s.urlInput}
              value={apiUrl}
              onChangeText={setApiUrl}
              onSubmitEditing={() => setEditingUrl(false)}
              onBlur={() => setEditingUrl(false)}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="url"
              placeholder="http://192.168.1.10:8000"
              placeholderTextColor="#8a8f95"
              autoFocus
            />
          ) : (
            <Pressable onPress={() => setEditingUrl(true)}>
              <Text style={s.server}>Server: {apiUrl || 'not set, tap to enter'}</Text>
            </Pressable>
          )}
        </View>
      )}

      {state.kind === 'result' && state.result.status === 'recognized' && (
        <Sheet>
          <Text style={ui.title}>{state.result.machine.name}</Text>
          <Text style={ui.meta}>{Math.round(state.result.confidence * 100)}% confident</Text>
          <Button primary title="Scan again" onPress={reset} />
        </Sheet>
      )}
      {state.kind === 'result' && state.result.status === 'unknown' && (
        <Sheet>
          <Text style={ui.title}>Machine not recognised</Text>
          <Button primary title="Try again" onPress={reset} />
        </Sheet>
      )}
      {state.kind === 'error' && (
        <Sheet>
          <Text style={ui.title}>Something went wrong</Text>
          <Text style={ui.meta}>
            Server: {apiUrl || 'not set'}
            {state.detail ? `\nDetails: ${state.detail}` : ''}
          </Text>
          <Button primary title="Try again" onPress={reset} />
        </Sheet>
      )}
    </View>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.dark },
  photo: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, opacity: 0.6 },
  topBar: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 18 },
  round: { width: 48, height: 48, borderRadius: 24, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center' },
  menuIcon: { fontSize: 22, color: colors.ink },
  pill: { backgroundColor: '#efefef', paddingHorizontal: 18, paddingVertical: 8, borderRadius: 999 },
  pillText: { fontWeight: '700', fontSize: 18, letterSpacing: 1, color: colors.ink },
  frame: { position: 'absolute', left: '12%', right: '12%', bottom: '38%' },
  corner: { position: 'absolute', width: 56, height: 56, borderColor: colors.white },
  tl: { left: 0, top: 0, borderLeftWidth: 6, borderTopWidth: 6, borderTopLeftRadius: 22 },
  tr: { right: 0, top: 0, borderRightWidth: 6, borderTopWidth: 6, borderTopRightRadius: 22 },
  bl: { left: 0, bottom: 0, borderLeftWidth: 6, borderBottomWidth: 6, borderBottomLeftRadius: 22 },
  br: { right: 0, bottom: 0, borderRightWidth: 6, borderBottomWidth: 6, borderBottomRightRadius: 22 },
  controls: { position: 'absolute', left: 0, right: 0, bottom: 0, alignItems: 'center', gap: 14, paddingHorizontal: 16 },
  hint: {
    flexDirection: 'row',
    gap: 8,
    alignItems: 'center',
    backgroundColor: 'rgba(18,18,18,0.85)',
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 999,
  },
  hintText: { color: colors.white, fontSize: 16 },
  shutter: {
    width: 92,
    height: 92,
    borderRadius: 46,
    backgroundColor: colors.white,
    borderWidth: 8,
    borderColor: 'rgba(255,255,255,0.3)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  shutterIcon: { fontSize: 40, color: colors.ink },
  row: { flexDirection: 'row', gap: 10 },
  link: { backgroundColor: 'rgba(18,18,18,0.85)', paddingHorizontal: 16, paddingVertical: 8, borderRadius: 999 },
  linkText: { color: colors.white, fontSize: 15, textDecorationLine: 'underline' },
  server: { color: '#c9ccd0', fontSize: 12 },
  urlInput: {
    width: '100%',
    backgroundColor: colors.white,
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 15,
    color: colors.ink,
  },
  tiles: { flexDirection: 'row', gap: 12, marginBottom: 6 },
  tile: { flex: 1, borderWidth: 2, borderColor: colors.ink, borderRadius: 16, paddingVertical: 10, alignItems: 'center' },
  tileBig: { fontSize: 26, fontWeight: '700', color: colors.ink },
  tileSmall: { fontSize: 15, color: colors.muted },
  camera: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0 },
  noCamera: { position: 'absolute', top: '30%', left: 32, right: 32, alignItems: 'center', gap: 14 },
  noCameraText: { color: colors.white, fontSize: 17, textAlign: 'center' },
});
