import { Composition } from "remotion";
import { OneForAll } from "./OneForAll";
import { Galeri } from "./Galeri";
import { TOTAL } from "./cues";

// Target dari tracker produksi: 1920x1080, 24 fps, 3:30 = 5040 frame.
export const Root: React.FC = () => (
  <>
    <Composition
      id="OneForAll"
      component={OneForAll}
      width={1920}
      height={1080}
      fps={24}
      durationInFrames={TOTAL}
    />
    <Composition
      id="Galeri"
      component={Galeri}
      width={1920}
      height={1080}
      fps={24}
      durationInFrames={1}
      defaultProps={{ files: [] as string[], cols: 4 }}
    />
  </>
);
