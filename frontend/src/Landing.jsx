import { Link } from 'react-router'
import Frames from './Frames'

export default function Landing() {
    return (
        <div className="flex min-h-screen flex-col overflow-hidden bg-flame font-body text-cocoa">
            <header className="flex items-center justify-between p-6 text-sm">
                <span className="font-display text-base font-extrabold">Short Studio</span>
                <Link to="/login" className="font-semibold underline-offset-4 hover:underline">Log in</Link>
            </header>
            <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col justify-center gap-10 px-6 pb-12">
                <div className="space-y-4">
                    <h1 className="font-display text-3xl font-extrabold tracking-tight sm:text-4xl">
                        Type a topic. Get a short video.
                    </h1>
                    <p className="max-w-md">Your script, scenes and voiceover, ready to edit and download.</p>
                    <Link to="/register"
                        className="inline-block rounded-full bg-cocoa px-6 py-3 text-sm font-semibold text-peach hover:bg-ember">
                        Create your account
                    </Link>
                </div>
                <Frames />
            </main>
        </div>
    )
}