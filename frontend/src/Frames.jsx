const FRAMES = [
    { sky: 'bg-apricot', sun: 'left-6 top-6', caption: 'Every story starts small.' },
    { sky: 'bg-peach', sun: 'left-1/2 top-3', caption: 'Then it finds a voice.' },
    { sky: 'bg-flame', sun: 'right-6 top-10', caption: 'And becomes a video.' },
]

const holes = {
    backgroundImage: 'repeating-linear-gradient(90deg, #fff1e2 0 12px, transparent 12px 28px)',
}

export default function Frames() {
    return (
        <div className="-rotate-3 rounded-md bg-cocoa px-3 py-3 shadow-2xl" aria-hidden="true">
            <div className="h-2" style={holes} />
            <div className="my-3 grid grid-cols-3 gap-3">
                {FRAMES.map((f) => (
                    <div key={f.caption} className={`relative aspect-video overflow-hidden ${f.sky}`}>
                        <div className={`absolute size-8 rounded-full bg-white/80 ${f.sun}`} />
                        <div className="absolute -bottom-10 -left-4 h-20 w-3/4 rounded-full bg-ember" />
                        <div className="absolute -bottom-12 -right-6 h-20 w-3/4 rounded-full bg-cocoa/80" />
                        <p className="absolute inset-x-1 bottom-1 text-center text-[10px] leading-tight text-white sm:text-xs">
                            {f.caption}
                        </p>
                    </div>
                ))}
            </div>
            <div className="h-2" style={holes} />
        </div>
    )
}