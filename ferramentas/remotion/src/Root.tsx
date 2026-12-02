import {Composition} from 'remotion';
import {TextoTeste} from './TextoTeste';
import {Edicao, EdicaoProps} from './Edicao';
import {EdicaoGabe, GabeProps} from './EdicaoGabe';

export const Root = () => (
  <>
    <Composition id="TextoTeste" component={TextoTeste} durationInFrames={60} fps={30} width={1080} height={1920}
      defaultProps={{texto: 'NA PRÁTICA'}} />
    {/* Edição de vídeo com rosto: render com --props=edicoes/<ed>/build/props.json */}
    <Composition id="Edicao" component={Edicao} fps={30} width={1080} height={1920} durationInFrames={300}
      defaultProps={{video: '', dur: 10, videoDur: 8, words: [], ev: {}, cuts: [0], zooms: [1]} as EdicaoProps}
      calculateMetadata={({props}) => ({durationInFrames: Math.round(props.dur * 30)})} />
    {/* Estilo @gabeberaldo (split tela, branco/preto/laranja) */}
    <Composition id="EdicaoGabe" component={EdicaoGabe} fps={30} width={1080} height={1920} durationInFrames={300}
      defaultProps={{video: '', dur: 10, videoDur: 8, words: [], ev: {}, segs: [{o: 0, d: 8, m: 'F'}]} as GabeProps}
      calculateMetadata={({props}) => ({durationInFrames: Math.round(props.dur * 30)})} />
  </>
);
