import { Directory, File, Paths } from 'expo-file-system';

/**
 * Recordings kept on this phone until the backend has them, so nothing anyone says is lost.
 * On the web, see recordings.web.ts
 */
const folder = () => {
  const directory = new Directory(Paths.document, 'unsent');
  directory.create({ intermediates: true, idempotent: true });
  return directory;
};
const fileOf = (id: string) => new File(folder(), `${id}.m4a`);

export async function keepRecording(id: string, uri: string): Promise<void> {
  await new File(uri).move(fileOf(id));
}

export async function attachRecording(
  form: FormData,
  field: string,
  id: string,
): Promise<void> {
  form.append(field, fileOf(id), `${id}.m4a`);
}

export async function removeRecording(id: string): Promise<void> {
  const file = fileOf(id);
  if (file.exists) file.delete();
}
