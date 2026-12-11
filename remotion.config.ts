import {Config} from "@remotion/cli/config";

// C: hampir penuh: cache webpack (~400 MB di node_modules/.cache) dimatikan; bundle sedikit lebih lambat.
Config.setCachingEnabled(false);
