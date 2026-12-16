import {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Sequence, cancelRender, continueRender, delayRender, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Caption, createTikTokStyleCaptions} from '@remotion/captions';

/** Legendas animadas sincronizadas com o áudio (palavra ativa destacada), estilo TikTok/Reels. */
export const Captions: React.FC<{src: string}> = ({src}) => {
  const [captions, setCaptions] = useState<Caption[] | null>(null);
  const [handle] = useState(() => delayRender('carregando legendas'));
  const {fps} = useVideoConfig();

  useEffect(() => {
    fetch(src)
      .then((r) => r.json())
      .then((d) => {
        setCaptions(d.captions as Caption[]);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [src, handle]);

  const pages = useMemo(
    () => (captions ? createTikTokStyleCaptions({captions, combineTokensWithinMilliseconds: 900}).pages : []),
    [captions],
  );

  return (
    <AbsoluteFill>
      {pages.map((page, i) => {
        const next = pages[i + 1];
        const from = Math.round((page.startMs / 1000) * fps);
        const until = next ? Math.round((next.startMs / 1000) * fps) : from + 3 * fps;
        if (until <= from) return null;
        return (
          <Sequence key={i} from={from} durationInFrames={until - from}>
            <Page page={page} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

const Page: React.FC<{page: ReturnType<typeof createTikTokStyleCaptions>['pages'][number]}> = ({page}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const vertical = height > width;
  const t = page.startMs + (frame / fps) * 1000;
  const pop = spring({frame, fps, config: {damping: 12, stiffness: 200}, durationInFrames: 10});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: vertical ? '22%' : '7%'}}>
      <div
        style={{
          fontFamily: 'Montserrat, Inter, Arial, sans-serif',
          fontWeight: 900,
          fontSize: Math.min(width, height) * (vertical ? 0.075 : 0.07),
          textAlign: 'center',
          textTransform: 'uppercase',
          maxWidth: '86%',
          transform: `scale(${interpolate(pop, [0, 1], [0.8, 1])})`,
          WebkitTextStroke: `${Math.min(width, height) * 0.006}px black`,
          paintOrder: 'stroke',
          textShadow: '0 8px 24px rgba(0,0,0,0.6)',
        }}
      >
        {page.tokens.map((tk) => {
          const active = tk.fromMs <= t && t < tk.toMs;
          return (
            <span key={tk.fromMs} style={{color: active ? '#FFD400' : 'white', transition: 'none'}}>
              {tk.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
