// Native transaction guard for the separately signed PuertoBravo cheats edition.
// Built with the Windows .NET Framework compiler; no script engine or game DLLs.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Web.Script.Serialization;
using Microsoft.Win32.SafeHandles;

internal static class ActualizacionComunidad
{
    private static readonly JavaScriptSerializer Json = new JavaScriptSerializer { MaxJsonLength = 64 * 1024 * 1024, RecursionLimit = 32 };
    private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
    private const string Marker = "data/edicion_comunidad.json";

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFile(string path, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool DeviceIoControl(SafeFileHandle file, uint code, IntPtr input, int inputSize, byte[] output, int outputSize, out int returned, IntPtr overlapped);

    // Scope checks and inventory names always use ordinary canonical paths.
    // Only the filesystem boundary receives an extended path, independently of
    // machine-wide Win32 long-path policy. Enumeration is normalized back first.
    private static string Full(string path)
    {
        if (String.IsNullOrEmpty(path)) throw new IOException("Ruta vacía");
        path = path.Replace('/', '\\');
        if (path.StartsWith(@"\\?\UNC\", StringComparison.OrdinalIgnoreCase)) path = @"\\" + path.Substring(8);
        else if (path.StartsWith(@"\\?\", StringComparison.OrdinalIgnoreCase))
        {
            path = path.Substring(4);
            if (path.Length < 3 || !Char.IsLetter(path[0]) || path[1] != ':' || path[2] != '\\')
                throw new IOException("Ruta de dispositivo rechazada");
        }
        if (path.StartsWith(@"\\.\", StringComparison.OrdinalIgnoreCase)) throw new IOException("Ruta de dispositivo rechazada");
        return Path.GetFullPath(path);
    }
    private static string Io(string path)
    {
        string full = Full(path);
        return full.StartsWith(@"\\", StringComparison.Ordinal) ? @"\\?\UNC\" + full.Substring(2) : @"\\?\" + full;
    }
    private static bool IsFile(string path) { return File.Exists(Io(path)); }
    private static bool IsDirectory(string path) { return Directory.Exists(Io(path)); }
    private static bool Exists(string path) { return IsFile(path) || IsDirectory(path); }
    private static IEnumerable<string> Entries(string path)
    {
        foreach (string entry in Directory.EnumerateFileSystemEntries(Io(path))) yield return Full(entry);
    }
    private static bool Same(string a, string b) { return String.Equals(Full(a).TrimEnd('\\'), Full(b).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase); }
    private static bool Child(string root, string path) { return Full(path).StartsWith(Full(root).TrimEnd('\\') + "\\", StringComparison.OrdinalIgnoreCase); }

    private static void Ordinary(string path)
    {
        string current = Full(path);
        while (!String.IsNullOrEmpty(current))
        {
            FileAttributes attributes;
            try { attributes = File.GetAttributes(Io(current)); }
            catch (FileNotFoundException) { attributes = 0; }
            catch (DirectoryNotFoundException) { attributes = 0; }
            if ((attributes & FileAttributes.ReparsePoint) != 0)
            {
                using (SafeFileHandle handle = CreateFile(Io(current), 0, 7, IntPtr.Zero, 3, 0x02200000, IntPtr.Zero))
                {
                    if (handle.IsInvalid) throw new IOException("No se pudo comprobar: " + current, Marshal.GetLastWin32Error());
                    byte[] bytes = new byte[16384]; int count;
                    if (!DeviceIoControl(handle, 0x000900a8, IntPtr.Zero, 0, bytes, bytes.Length, out count, IntPtr.Zero) || count < 8)
                        throw new IOException("No se pudo comprobar el enlace: " + current, Marshal.GetLastWin32Error());
                    uint tag = BitConverter.ToUInt32(bytes, 0);
                    // OneDrive/Cloud placeholders do not redirect traversal; junctions,
                    // symlinks and unknown reparse providers are not accepted.
                    if ((tag & 0xffff0fffU) != 0x9000001aU)
                        throw new IOException("Enlace rechazado: " + current);
                }
            }
            string trimmed = current.TrimEnd('\\');
            current = Same(current, Path.GetPathRoot(current)) ? null : Path.GetDirectoryName(trimmed);
        }
    }

    private static string Inside(string root, string relative)
    {
        if (String.IsNullOrEmpty(relative) || Path.IsPathRooted(relative) || relative.IndexOf(':') >= 0 ||
            relative.Replace('\\', '/').Split('/').Any(p => p.Length == 0 || p == "." || p == ".."))
            throw new IOException("Ruta relativa rechazada: " + relative);
        string path = Full(Path.Combine(root, relative));
        if (!Child(root, path)) throw new IOException("Ruta fuera del destino: " + path);
        Ordinary(path);
        return path;
    }

    private static void NoLinks(string root)
    {
        Ordinary(root);
        var pending = new Stack<string>(); pending.Push(Full(root));
        while (pending.Count != 0)
        {
            string current = pending.Pop(); Ordinary(current);
            foreach (string entry in Entries(current))
            {
                Ordinary(entry);
                if (IsDirectory(entry)) pending.Push(entry);
            }
        }
    }

    private static string Hash(string path)
    {
        Ordinary(path);
        using (var file = new FileStream(Io(path), FileMode.Open, FileAccess.Read, FileShare.Read))
        using (var algorithm = SHA256.Create())
            return BitConverter.ToString(algorithm.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
    }

    private static Dictionary<string, object> Obj(object value) { return (Dictionary<string, object>)value; }
    private static string Text(Dictionary<string, object> value, string key) { return (string)value[key]; }
    private static IEnumerable<object> Items(object value) { return ((IEnumerable)value).Cast<object>(); }
    private static Dictionary<string, object> Read(string path)
    {
        Ordinary(path);
        if (new FileInfo(Io(path)).Length > 64 * 1024 * 1024) throw new IOException("Inventario demasiado grande: " + path);
        return Obj(Json.DeserializeObject(File.ReadAllText(Io(path), Utf8)));
    }
    private static void Write(string path, object value) { Ordinary(path); File.WriteAllText(Io(path), Json.Serialize(value), Utf8); }

    private static Dictionary<string, object> Inventory(string root, string relative)
    {
        string path = Inside(root, relative), kind = "ausente";
        // El audio se añade archivo por archivo, nunca se refleja ni se borra
        // al recuperar una instalación. Un ámbito padre también lo abarcaría.
        var parts = relative.Replace('\\', '/').Split('/').Select(p => p.TrimEnd(' ', '.')).ToArray();
        if (String.Equals(parts[0], "data", StringComparison.OrdinalIgnoreCase) &&
            (parts.Length == 1 || new[] { "sonidos", "musica", "radio" }.Contains(parts[1], StringComparer.OrdinalIgnoreCase)))
            throw new IOException("Ámbito de audio personal rechazado");
        var entries = new List<string>();
        if (IsFile(path)) { kind = "archivo"; entries.Add(Hash(path)); }
        else if (IsDirectory(path))
        {
            kind = "carpeta";
            var pending = new Stack<string>(); pending.Push(path);
            while (pending.Count != 0)
            {
                string current = pending.Pop(); Ordinary(current);
                foreach (string entry in Entries(current))
                {
                    Ordinary(entry);
                    string sub = entry.Substring(path.Length).TrimStart('\\');
                    if (IsDirectory(entry)) { entries.Add("D|" + sub); pending.Push(entry); }
                    else entries.Add("F|" + sub + "|" + Hash(entry));
                }
            }
            entries.Sort(StringComparer.Ordinal);
        }
        return new Dictionary<string, object> { { "rel", relative }, { "tipo", kind }, { "entradas", entries.ToArray() } };
    }
    private static bool EqualInventory(Dictionary<string, object> a, Dictionary<string, object> b)
    {
        return Text(a, "tipo") == Text(b, "tipo") && Items(a["entradas"]).Cast<string>().SequenceEqual(Items(b["entradas"]).Cast<string>(), StringComparer.Ordinal);
    }
    private static void Verify(string root, object records)
    {
        foreach (object record in Items(records))
        {
            var expected = Obj(record);
            if (!EqualInventory(Inventory(root, Text(expected, "rel")), expected))
                throw new IOException("Inventario distinto: " + Inside(root, Text(expected, "rel")));
        }
    }

    private static string Quote(string value)
    {
        if (value.IndexOf('"') >= 0 || value.IndexOf('\n') >= 0 || value.IndexOf('\r') >= 0) throw new IOException("Argumento rechazado");
        return "\"" + value.TrimEnd('\\') + "\"";
    }
    private static void Mirror(string source, string destination)
    {
        Ordinary(source); Ordinary(destination);
        var start = new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "robocopy.exe"),
            Quote(Full(source)) + " " + Quote(Full(destination)) + " /mir /r:2 /w:1 /njh /njs /ndl /nfl /np");
        start.UseShellExecute = false; start.CreateNoWindow = true;
        using (var process = Process.Start(start))
        {
            process.WaitForExit();
            if (process.ExitCode >= 8) throw new IOException("No se pudo restaurar: " + destination + " (" + process.ExitCode + ")");
        }
    }
    private static void DeleteManaged(string root, string relative)
    {
        string path = Inside(root, relative);
        if (!Exists(path)) return;
        // Enumerate and validate the exact scoped tree before any deletion; then
        // check each entry again. Directory.Delete never follows a junction.
        if (IsDirectory(path))
        {
            NoLinks(path);
            foreach (string entry in Entries(path))
                DeleteManaged(root, entry.Substring(Full(root).TrimEnd('\\').Length).TrimStart('\\'));
            Ordinary(path); Directory.Delete(Io(path), false);
        }
        else { Ordinary(path); File.SetAttributes(Io(path), File.GetAttributes(Io(path)) & ~FileAttributes.ReadOnly); File.Delete(Io(path)); }
    }

    private static void Run(string binding, string action)
    {
        string work = Path.GetDirectoryName(Full(binding)); Ordinary(work);
        var d = Read(binding);
        string program = Full(Text(d, "programa")), next = Full(Text(d, "nueva")), backup = Full(Text(d, "copia"));
        foreach (string root in new[] { program, next, backup }) Ordinary(root);
        if (!Child(Path.Combine(program, "data", "recuperacion_actualizaciones"), backup) ||
            Same(program, next) || Child(next, program) ||
            (Child(program, next) && !Child(Path.Combine(program, "data", "actualizacion"), next)))
            throw new IOException("Ámbito de actualización rechazado");
        string executable = Process.GetCurrentProcess().MainModule.FileName;
        if (!Same(Path.GetDirectoryName(executable), work) || Hash(executable) != Text(d, "guardia_sha256") ||
            Hash(executable + ".config") != Text(d, "guardia_config_sha256"))
            throw new IOException("Verificador de actualización distinto");
        string statePath = Inside(work, "comunidad-inventarios.json");
        if (action == "preparar")
        {
            if (Hash(Inside(program, Marker)) != Text(d, "marca_anterior") || Hash(Inside(next, Marker)) != Text(d, "marca_nueva"))
                throw new IOException("La edición ha cambiado");
            NoLinks(program); NoLinks(next);
            var old = Items(d["alcances"]).Cast<string>().Select(r => Inventory(program, r)).ToArray();
            var fresh = Items(d["exactos"]).Cast<string>().Select(r => Inventory(next, r)).ToArray();
            Write(statePath, new Dictionary<string, object> { { "anterior", old }, { "nueva", fresh } });
        }
        else
        {
            var state = Read(statePath);
            if (action == "copia")
            {
                Verify(program, state["anterior"]); Verify(backup, state["anterior"]);
                File.Copy(Io(statePath), Io(Inside(backup, "comunidad-recuperacion.json")), true);
            }
            else if (action == "nueva") Verify(program, state["nueva"]);
            else if (action == "restaurar")
            {
                Verify(backup, state["anterior"]);
                foreach (object item in Items(state["anterior"]))
                {
                    var record = Obj(item); string relative = Text(record, "rel");
                    string dest = Inside(program, relative), source = Inside(backup, relative);
                    var actual = Inventory(program, relative);
                    switch (Text(record, "tipo"))
                    {
                        case "ausente": DeleteManaged(program, relative); break;
                        case "carpeta": Mirror(source, dest); break;
                        case "archivo":
                            if (!EqualInventory(actual, record)) File.Copy(Io(source), Io(dest), true);
                            break;
                        default: throw new IOException("Tipo de inventario desconocido");
                    }
                }
                Verify(program, state["anterior"]);
            }
            else throw new IOException("Acción desconocida: " + action);
        }
    }

    private static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        try
        {
            if (args.Length != 2) throw new ArgumentException("Uso: PuertoBravoActualizar.exe enlace.json preparar|copia|nueva|restaurar");
            Run(args[0], args[1]); return 0;
        }
        catch (Exception error) { Console.WriteLine(error.GetType().Name + ": " + error.Message); return 1; }
    }
}
