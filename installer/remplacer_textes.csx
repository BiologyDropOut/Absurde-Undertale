// Script lance par UndertaleModTool pendant l'installation.
// Il lit donnees/traductions_fr.json  {"cle": "texte traduit", ...}  et remplace, dans le script
// "textdata_en" du jeu, chaque ligne  ds_map_add(global.text_data_en, "cle", "texte anglais");
// Les autres chaines du jeu (noms internes, etc.) ne sont jamais touchees.
using System.IO;
using System.Text.Json;
using UndertaleModLib.Models;

string chemin = Environment.GetEnvironmentVariable("UT_REMPLACEMENTS");
var remp = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(chemin));
var code = Data.Code.ByName("gml_Script_textdata_en");
if (code == null) throw new Exception("Ce data.win ne ressemble pas a Undertale (script de textes introuvable).");
var cache = new Dictionary<string, UndertaleString>();
UndertaleInstruction valeur = null;   // le jeu empile d'abord le texte, puis la cle
int n = 0;
foreach (var ins in code.Instructions)
{
    if (ins.Kind == UndertaleInstruction.Opcode.Call) { valeur = null; continue; }
    if (ins.Type1 != UndertaleInstruction.DataType.String || ins.ValueString == null) continue;
    if (valeur == null) { valeur = ins; continue; }
    if (remp.TryGetValue(ins.ValueString.Resource.Content, out string nouveau))
    {
        if (!cache.TryGetValue(nouveau, out var s))
        {
            s = new UndertaleString(nouveau);
            Data.Strings.Add(s);
            cache[nouveau] = s;
        }
        valeur.ValueString.Resource = s;
        n++;
    }
    valeur = null;
}
Console.WriteLine($"{n} textes remplaces sur {remp.Count}");
if (n < remp.Count * 0.9)
    throw new Exception("Trop de textes introuvables : ce data.win n'est pas la version attendue d'Undertale. Rien n'a ete modifie.");
