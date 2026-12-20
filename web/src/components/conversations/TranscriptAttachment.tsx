import type { Attachment } from "@/types";
import { api } from "@/services/api";
import { AttachmentAudio } from "./AttachmentAudio";
import { AttachmentFile } from "./AttachmentFile";
import { AttachmentImage } from "./AttachmentImage";

export function TranscriptAttachment({ attachment }: { attachment: Attachment }) {
    if (attachment.type === "image") return <AttachmentImage attachment={attachment} />;
    if (attachment.type === "audio") return <AttachmentAudio attachment={attachment} />;
    if (attachment.type !== "video" || !attachment.found || !attachment.url) {
        return <AttachmentFile attachment={attachment} />;
    }
    return (
        <div className="space-y-1 text-sm">
            <p>{attachment.filename}</p>
            <video controls preload="none" className="max-h-96 max-w-full rounded" aria-label={attachment.filename}>
                <source src={api.getMediaUrl(attachment.url)} type={attachment.mime_type ?? undefined} />
                Your browser could not play this archived video.
            </video>
        </div>
    );
}
