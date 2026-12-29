import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/services.dart';

/// Plays the sound and vibration that mark the end of a workout phase.
///
/// `SystemSound.play(SystemSoundType.alert)` is silent on Android, hence the
/// bundled sound. It mixes with the user's music instead of stopping it.
class WorkoutCuePlayer {
  static const String _cueAsset = 'sounds/timer_cue.wav';

  AudioPlayer? _player;

  Future<void> play() async {
    try {
      await HapticFeedback.heavyImpact();
      AudioPlayer? player = _player;
      if (player == null) {
        player = AudioPlayer();
        _player = player;
        await player.setAudioContext(
          AudioContextConfig(
            focus: AudioContextConfigFocus.mixWithOthers,
          ).build(),
        );
      }
      await player.stop();
      await player.play(AssetSource(_cueAsset));
    } catch (_) {
      // A missing sound must never interrupt a workout.
    }
  }

  Future<void> dispose() async {
    final AudioPlayer? player = _player;
    _player = null;
    try {
      await player?.dispose();
    } catch (_) {
      // Nothing to release.
    }
  }
}
